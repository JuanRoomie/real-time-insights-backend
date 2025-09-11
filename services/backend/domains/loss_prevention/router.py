from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from core.db import get_db
from .service import overview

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
