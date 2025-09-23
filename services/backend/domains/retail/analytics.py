# services/backend/domains/retail/analytics.py
from datetime import datetime
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from sqlalchemy import text

def overview(db: Session, dt_from: datetime, dt_to: datetime) -> Dict[str, Any]:
    params = {"dt_from": dt_from, "dt_to": dt_to}

    # 1) Visitantes (n sesiones) y duración promedio
    row = db.execute(text("""
        SELECT
          COUNT(*)::int AS sessions,
          COALESCE(AVG(duration_s), 0)::int AS avg_duration_s,
          COALESCE(SUM(CASE WHEN converted THEN 1 ELSE 0 END), 0)::int AS conversions
        FROM visit_session
        WHERE ts_enter >= :dt_from AND ts_enter < :dt_to
    """), params).fetchone()
    total_visitors     = row.sessions
    avg_visit_duration = row.avg_duration_s
    conversions        = row.conversions
    conversion_rate    = (conversions / total_visitors) if total_visitors > 0 else 0.0

    # 2) Métricas por zona (visitas, dwell total y promedio)
    zone_rows = db.execute(text("""
        SELECT
          z.name                    AS zone,
          COUNT(*)::int             AS visits,
          COALESCE(SUM(dwell_s),0)::int AS total_dwell_s,
          COALESCE(AVG(dwell_s),0)::int AS avg_dwell_s
        FROM zone_visit zv
        JOIN zone z ON z.zone_id = zv.zone_id
        WHERE zv.ts_enter >= :dt_from AND zv.ts_enter < :dt_to
        GROUP BY z.name
        ORDER BY visits DESC, zone ASC
    """), params).fetchall()
    zone_stats = [
        {
            "zone": r.zone,
            "visits": r.visits,
            "total_dwell_s": r.total_dwell_s,
            "avg_dwell_s": r.avg_dwell_s,
        } for r in zone_rows
    ]

    # 3) Peak hours (conteo por hora UTC de ts_enter)
    peak_rows = db.execute(text("""
        SELECT
          date_trunc('hour', ts_enter) AS hour_bucket,
          COUNT(*)::int                AS cnt
        FROM visit_session
        WHERE ts_enter >= :dt_from AND ts_enter < :dt_to
        GROUP BY 1
        ORDER BY 1
    """), params).fetchall()
    peak_hours = [
        {
            "hour": r.hour_bucket.isoformat() + "Z",
            "count": r.cnt
        } for r in peak_rows
    ]

    # 4) Tendencia diaria (visitantes por día de ts_enter)
    trend_rows = db.execute(text("""
        SELECT
          date_trunc('day', ts_enter)::date AS day,
          COUNT(*)::int AS visitors
        FROM visit_session
        WHERE ts_enter >= :dt_from AND ts_enter < :dt_to
        GROUP BY 1
        ORDER BY 1
    """), params).fetchall()
    daily_trend = [
        {
            "day": r.day.isoformat(),  # YYYY-MM-DD
            "visitors": r.visitors
        } for r in trend_rows
    ]

    return {
        "range": {
            "from": dt_from.isoformat() + "Z",
            "to":   dt_to.isoformat() + "Z",
        },
        "totals": {
            "visitors": total_visitors,
            "avg_visit_duration_s": avg_visit_duration,
            "conversions": conversions,
            "conversion_rate": conversion_rate,
        },
        "zones": zone_stats,
        "peak_hours": peak_hours,
        "daily_trend": daily_trend,
    }
