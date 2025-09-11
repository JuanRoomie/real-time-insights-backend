import json
from datetime import datetime
from typing import Optional
from sqlalchemy import text

def _to_dt(ts: str) -> datetime:
    try:
        return datetime.utcfromtimestamp(float(ts))
    except Exception:
        try:
            return datetime.fromisoformat(ts.replace("Z",""))
        except Exception:
            return datetime.utcnow()

def _station_id_for(db, name: Optional[str], fallback: Optional[int]) -> Optional[int]:
    if fallback: return fallback
    if not name: return None
    row = db.execute(text("SELECT station_id FROM station WHERE name=:n LIMIT 1"), {"n": name}).fetchone()
    if row: return int(row[0])
    row = db.execute(text("INSERT INTO station (name) VALUES (:n) RETURNING station_id"), {"n": name}).fetchone()
    db.commit()
    return int(row[0]) if row else None

def insert_event(db, evt) -> int:
    ts_dt = _to_dt(evt.ts)
    st_id = _station_id_for(db, evt.station, evt.station_id)

    extra_payload = (
        {"frame": evt.frame, "bbox": evt.bbox.model_dump() if evt.bbox else None}
        if evt.extra is None else evt.extra
    )

    sql = text("""
        INSERT INTO incident
        (ts, station_id, source_id, pipeline_id, type, subject, rule,
        track_id, class_id, label, sku,
        session_id, reid,
        conf, roi, line, extra)
        VALUES
        (:ts, :station_id, :source_id, :pipeline_id, :type, :subject, :rule,
        :track_id, :class_id, :label, :sku,
        :session_id, :reid,
        :conf, :roi, :line, CAST(:extra AS JSONB))
        RETURNING incident_id
    """)
    rule_val = evt.rule or evt.type or "EVENT"

    params = {
    "ts": ts_dt, "station_id": st_id, "source_id": evt.source_id, "pipeline_id": evt.pipeline_id,
    "type": evt.type, "subject": evt.subject, "rule": rule_val,   # <-- aquí
    "track_id": evt.track_id, "class_id": evt.class_id, "label": evt.label, "sku": evt.sku,
    "session_id": evt.session_id, "reid": evt.reid,
    "conf": evt.confidence, "roi": evt.roi, "line": evt.line,
    "extra": json.dumps(extra_payload),
    }


    row = db.execute(sql, params).fetchone()
    db.commit()
    return int(row[0])
