from typing import List, Dict, Any
from fastapi import APIRouter, Request, HTTPException, Depends
from sqlalchemy.orm import Session
from core.config import API_TOKEN
from core.db import get_db
from .schemas import BaseVisionEvent, TheftEvent
from .repo import insert_event

router = APIRouter(prefix="/events", tags=["events"])

def _require_token(request: Request):
    token = request.headers.get("x-api-key")
    if token != API_TOKEN:
        raise HTTPException(status_code=401, detail="invalid token")

@router.post("")
async def post_events(request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Colector genérico. Acepta 1 o lista de eventos con campos:
    ts, station(_id), source_id, pipeline_id, type, subject, rule,
    track_id, class_id, label, sku, session_id, reid, confidence, roi, line, bbox, extra.
    """
    _require_token(request)
    body = await request.json()
    payload: List[dict] = body if isinstance(body, list) else [body]
    accepted: List[int] = []
    for raw in payload:
        evt = BaseVisionEvent(**raw)
        eid = insert_event(db, evt)
        accepted.append(eid)
    return {"ok": True, "accepted": accepted, "count": len(accepted)}

# Back-compat: /events/theft sigue funcionando (redirige al genérico)
@router.post("/theft")
async def post_theft(request: Request, db: Session = Depends(get_db)) -> Dict[str, Any]:
    _require_token(request)
    body = await request.json()
    payload: List[dict] = body if isinstance(body, list) else [body]
    accepted: List[int] = []
    for raw in payload:
        evt = TheftEvent(**raw)
        eid = insert_event(db, evt)
        accepted.append(eid)
    return {"ok": True, "accepted": accepted, "count": len(accepted)}
