from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from core.db import get_db
from .service import overview
from fastapi import Query
from sqlalchemy import text


router = APIRouter(prefix="/lp/analytics", tags=["loss-prevention"])

def _to_dt(ts: str) -> datetime:
    try:
        from datetime import datetime as dt
        return dt.utcfromtimestamp(float(ts))
    except Exception:
        try:
            return datetime.fromisoformat(ts.replace("Z",""))
        except Exception:
            return datetime.utcnow()

@router.get("/overview")
def analytics_overview(
    from_ts: Optional[str] = None,
    to_ts: Optional[str] = None,
    type: Optional[str] = None,       # NEW: filtro por tipo
    subject: Optional[str] = None,    # NEW: filtro por sujeto
    db: Session = Depends(get_db)
):
    dt_from = _to_dt(from_ts) if from_ts else datetime.min
    dt_to   = _to_dt(to_ts) if to_ts else datetime.max
    return overview(db, dt_from, dt_to, type, subject)


@router.get("/incidents")
def list_incidents(
    from_ts: Optional[str] = None,
    to_ts: Optional[str] = None,
    type: Optional[str] = None,
    subject: Optional[str] = None,
    limit: int = 20,
    db: Session = Depends(get_db),
):
    dt_from = _to_dt(from_ts) if from_ts else datetime.min
    dt_to   = _to_dt(to_ts)   if to_ts   else datetime.max

    sql = text("""
        SELECT i.incident_id, i.ts,
            COALESCE(s.name, 'Unknown') AS station,
            i.type, i.subject, i.label, i.sku
        FROM incident i
        LEFT JOIN station s ON s.station_id = i.station_id
        WHERE i.ts >= :from_ts AND i.ts < :to_ts
        AND (:type IS NULL OR i.type = :type)
        AND (:subject IS NULL OR i.subject = :subject)
        ORDER BY i.ts DESC
        LIMIT :limit
    """)
    rows = db.execute(sql, {
        "from_ts": dt_from,
        "to_ts": dt_to,
        "type": type,
        "subject": subject,
        "limit": limit,
    }).fetchall()

    # Normaliza a ISO-Z para el front (si llega con offset, lo dejamos como Z)
    out = []
    for r in rows:
        ts = r.ts
        try:
            iso = ts.isoformat()
            if iso.endswith("+00:00"):
                iso = iso.replace("+00:00", "Z")
        except Exception:
            iso = str(ts)
        out.append({
            "id": r.incident_id,
            "ts": iso,
            "station": r.station,
            "type": r.type,
            "subject": r.subject,
            "label": getattr(r, "label", None),
            "sku": getattr(r, "sku", None),
        })
    return out
