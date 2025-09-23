# backend/services/backend/domains/retail/service.py
from datetime import datetime
from sqlalchemy.sql import text
from sqlalchemy.orm import Session

def retail_overview(db: Session, dt_from: datetime, dt_to: datetime):
    # 1) Visitantes (sesiones únicas) en ventana
    visitors = db.execute(text("""
        SELECT COUNT(DISTINCT track_key) AS cnt
        FROM visit_session
        WHERE ts_enter >= :from AND ts_enter < :to
    """), {"from": dt_from, "to": dt_to}).scalar() or 0

    # 2) Promedio de dwell por zona (en segundos) - global
    avg_dwell_sec = db.execute(text("""
        SELECT COALESCE(AVG(dwell_s),0)
        FROM zone_visit zv
        JOIN visit_session s ON s.session_id = zv.session_id
        WHERE zv.ts_enter >= :from AND zv.ts_enter < :to
    """), {"from": dt_from, "to": dt_to}).scalar() or 0

    # 3) Peak hours (conteo por hora)
    peak_rows = db.execute(text("""
        SELECT date_trunc('hour', zv.ts_enter) AS h, COUNT(*) AS visits
        FROM zone_visit zv
        WHERE zv.ts_enter >= :from AND zv.ts_enter < :to
        GROUP BY 1
        ORDER BY 1
        LIMIT 8
    """), {"from": dt_from, "to": dt_to}).fetchall()
    peak_hours = [{"hour": r[0].isoformat(), "visits": int(r[1])} for r in peak_rows]

    # 4) Zone performance
    zone_rows = db.execute(text("""
        SELECT z.name AS zone, COUNT(*) AS visits, COALESCE(AVG(zv.dwell_s),0) AS avg_dwell
        FROM zone_visit zv
        JOIN zone z ON z.zone_id = zv.zone_id
        WHERE zv.ts_enter >= :from AND zv.ts_enter < :to
        GROUP BY z.name
        ORDER BY visits DESC
    """), {"from": dt_from, "to": dt_to}).fetchall()
    zone_performance = [
        {"zone": r[0], "visits": int(r[1]), "avgDwellSec": float(r[2])}
        for r in zone_rows
    ]

    return {
        "visitors": int(visitors),
        "avgDwellSec": float(avg_dwell_sec),
        "peakHours": peak_hours,
        "zonePerformance": zone_performance,
    }
