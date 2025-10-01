from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from core.db import get_db
from domains.selfcheckout import repo as screpo 
from domains.selfcheckout import service as scsvc
from uuid import UUID
# Si ya tienes seguridad por API Key o Bearer, descomenta y úsala:
# from core.security import require_api_key
# security_deps = [Depends(require_api_key)]
# Si aún no, lo dejamos sin dependencias de auth:
security_deps = []

from . import schemas, service

router = APIRouter(
    prefix="/selfcheckout",
    tags=["SelfCheckout"],
    # Puedes agregar docs específicas aquí si lo deseas
)

@router.post(
    "/session",
    response_model=schemas.SessionSummary,
    status_code=status.HTTP_201_CREATED,
    dependencies=security_deps,
)
def start_session(db: Session = Depends(get_db)):
    """
    Crea una sesión (carrito) en estado 'open' y devuelve el snapshot inicial.
    """
    s = service.start_session(db)
    return service.get_cart(db, s.id)

@router.get(
    "/session/{session_id}",
    response_model=schemas.SessionSummary,
    dependencies=security_deps,
)
def get_session(session_id: str, db: Session = Depends(get_db)):
    """
    Devuelve el carrito (items, total, estado) de una sesión dada.
    Funciona tanto si está 'open' como 'closed'.
    """
    return service.get_cart(db, session_id)

@router.post(
    "/session/{session_id}/scan",
    response_model=schemas.ScanResponse,
    status_code=status.HTTP_200_OK,
    dependencies=security_deps,
)
def scan(session_id: str, req: schemas.ScanRequest, db: Session = Depends(get_db)):
    """
    Agrega (+1) un producto al carrito. Si llega el mismo detection_id
    (idempotencia), NO duplica y devuelve el carrito vigente.
    """
    return service.scan_item(db, session_id, req)

@router.post(
    "/session/{session_id}/remove",
    response_model=schemas.SessionSummary,
    dependencies=security_deps,
)
def remove(session_id: str, req: schemas.RemoveRequest, db: Session = Depends(get_db)):
    """
    Decrementa 'quantity' de un producto en el carrito; si queda en 0, elimina la línea.
    """
    return service.remove_item(db, session_id, req)

@router.post(
    "/session/{session_id}/close",
    response_model=schemas.SessionSummary,
    dependencies=security_deps,
)
def close(session_id: str, db: Session = Depends(get_db)):
    """
    Cierra la sesión (no acepta más modificaciones) y devuelve el resumen final.
    """
    return service.close(db, session_id)


class BindSessionPayload(BaseModel):
    session_id: UUID

@router.post("/station/{station_id}/bind", status_code=204)
def bind_station_session(station_id: str, body: BindSessionPayload, db: Session = Depends(get_db)):
    ok = screpo.bind_station_session(db, station_id=station_id, session_id=body.session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Station not found")
    return

@router.get("/station/{station_id}/session")
def get_station_session(station_id: str, db: Session = Depends(get_db)):
    sess = screpo.get_station_current_session(db, station_id=station_id)
    if not sess:
        raise HTTPException(status_code=404, detail="No session bound")
    return {"station_id": station_id, "session_id": str(sess)}

@router.post("/session/{session_id}/item/{product_code}/decrement")
def decrement_item(session_id: UUID, product_code: str, db: Session = Depends(get_db)):
    return scsvc.decrement_item(db, session_id, product_code)

@router.delete("/session/{session_id}/item/{product_code}")
def delete_item(session_id: UUID, product_code: str, db: Session = Depends(get_db)):
    return scsvc.remove_item(db, session_id, product_code)