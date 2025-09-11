from typing import Dict, Any, Optional
from sqlalchemy import text

def overview(db, dt_from, dt_to, type_filter: Optional[str], subject_filter: Optional[str]) -> Dict[str, Any]:
    where = ["ts BETWEEN :from AND :to"]
    args = {"from": dt_from, "to": dt_to}
    if type_filter:
        where.append("type = :type")
        args["type"] = type_filter
    if subject_filter:
        where.append("subject = :subject")
        args["subject"] = subject_filter
    where_sql = " AND ".join(where)

    total = db.execute(text(f"""
        SELECT COUNT(*) FROM incident
        WHERE {where_sql}
    """), args).scalar_one()

    rows_st = db.execute(text(f"""
        SELECT COALESCE(s.name, CONCAT('source#', i.source_id)) AS station, COUNT(*) AS cnt
        FROM incident i
        LEFT JOIN station s ON s.station_id = i.station_id
        WHERE {where_sql}
        GROUP BY station
        ORDER BY cnt DESC
    """), args).fetchall()
    station_performance = []
    for st, cnt in rows_st:
        risk = "low"
        if cnt >= 10: risk = "high"
        elif cnt >= 5: risk = "medium"
        station_performance.append({"station": st, "incidents": int(cnt), "risk": risk})

    rows_pk = db.execute(text(f"""
        SELECT date_trunc('hour', ts) AS h, COUNT(*) AS c
        FROM incident
        WHERE {where_sql}
        GROUP BY h ORDER BY h
    """), args).fetchall()
    peak_times = [{"hour": h.isoformat()+"Z", "incidents": int(c)} for (h,c) in rows_pk]

    rows_items = db.execute(text(f"""
        SELECT COALESCE(NULLIF(label,''), CONCAT('class_', class_id::text)) AS item, COUNT(*) AS attempts
        FROM incident
        WHERE {where_sql}
        GROUP BY item ORDER BY attempts DESC LIMIT 10
    """), args).fetchall()
    common_items = [{"item": i, "attempts": int(c)} for (i,c) in rows_items]

    return {
        "incidents": int(total),
        "estimatedSavings": float(total) * 70.0,
        "incidentRate": None,
        "stationPerformance": station_performance,
        "peakTimes": peak_times,
        "commonItems": common_items,
        "weeklySummary": {
            "total": int(total),
            "prevented": int(total),
            "preventionRate": 1.0 if total > 0 else None
        }
    }
