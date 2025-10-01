from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from uuid import UUID
from typing import Dict, Any

from . import schemas
from .models import SCProduct, SCSession
from .repo import (
    create_session, get_session, get_or_create_product, upsert_increment_line_item,
    decrement_or_remove_line_item, insert_event, has_idempotent_event,
    list_line_items, compute_total_cents, close_session, decrement_or_delete_line, find_line_by_code,
    append_event
)

# ------------------------------
# Helpers internos (serialización)
# ------------------------------
def _build_summary(db: Session, s: SCSession) -> schemas.SessionSummary:
    items = list_line_items(db, s.id)
    total = compute_total_cents(db, s.id)
    return schemas.SessionSummary(
        session_id=str(s.id),
        status=s.status,
        started_at=s.started_at,
        closed_at=s.closed_at,
        items=[
            schemas.CartItem(
                product_code=li.product.code,
                name=li.product.name,
                unit_price_cents=li.unit_price_cents,
                quantity=li.quantity,
                subtotal_cents=li.unit_price_cents * li.quantity,
            )
            for li in items
        ],
        total_cents=total,
    )

def _ensure_session_open(db: Session, session_id) -> SCSession:
    s = get_session(db, session_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    if s.status != "open":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=f"Session is {s.status}")
    return s

# ------------------------------
# Casos de uso (negocio)
# ------------------------------
def start_session(db: Session) -> SCSession:
    """
    Crea una nueva sesión (carrito) en estado 'open'.
    Devuelve la sesión persistida con ID listo para usarse.
    """
    return create_session(db)

def get_cart(db: Session, session_id) -> schemas.SessionSummary:
    """
    Lee el carrito (sirve tanto para sesiones abiertas como cerradas).
    """
    s = get_session(db, session_id)
    if not s:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")
    return _build_summary(db, s)

def scan_item(db: Session, session_id, req: schemas.ScanRequest) -> schemas.ScanResponse:
    """
    Agrega un producto (+1) al carrito. Idempotencia por detection_id:
    si llega el mismo detection_id, NO duplica la cantidad y regresa el estado actual.
    """
    s = _ensure_session_open(db, session_id)

    # Idempotencia: si ya procesamos este detection_id en esta sesión, no modificar estado.
    if req.detection_id and has_idempotent_event(db, s.id, req.detection_id):
        summary = _build_summary(db, s)
        last = next((i for i in summary.items if i.product_code == req.product_code), None)
        if last is None:
            # Si el frame duplicado llegó antes del primer insert real —caso raro—,
            # devolvemos un "last_item" neutral para no romper la UI.
            last = schemas.CartItem(
                product_code=req.product_code,
                name=req.name,
                unit_price_cents=req.unit_price_cents,
                quantity=0,
                subtotal_cents=0,
            )
        return schemas.ScanResponse(last_item=last, cart=summary)

    # Crear/obtener producto del catálogo y actualizar línea (+1)
    prod = get_or_create_product(db, req.product_code, req.name, req.unit_price_cents)
    line = upsert_increment_line_item(db, s.id, prod, req.unit_price_cents)

    # Auditar evento (para trazabilidad y futura analítica)
    insert_event(
        db,
        s.id,
        event_type="scan",
        source=req.source,
        idempotency_key=req.detection_id,
        payload=req.model_dump(),
    )

    # Commit atómico del flujo
    db.commit()
    db.refresh(s)
    db.refresh(line)

    summary = _build_summary(db, s)
    last = next((i for i in summary.items if i.product_code == prod.code), None)
    # Por construcción debe existir; si no, es un bug.
    if last is None:
        raise HTTPException(status_code=500, detail="Inconsistent state after scan")
    return schemas.ScanResponse(last_item=last, cart=summary)

def remove_item(db: Session, session_id, req: schemas.RemoveRequest) -> schemas.SessionSummary:
    """
    Decrementa 'quantity' del producto en el carrito; si llega a 0, elimina la línea.
    """
    s = _ensure_session_open(db, session_id)

    prod = db.query(SCProduct).filter(SCProduct.code == req.product_code).first()
    if not prod:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    decrement_or_remove_line_item(db, s.id, prod, req.quantity)

    insert_event(
        db,
        s.id,
        event_type="decrement",
        source="api",
        idempotency_key=None,
        payload=req.model_dump(),
    )

    db.commit()
    return _build_summary(db, s)

def close(db: Session, session_id) -> schemas.SessionSummary:
    """
    Cierra la sesión (no acepta más modificaciones).
    """
    s = _ensure_session_open(db, session_id)

    insert_event(db, s.id, event_type="close", source="api", idempotency_key=None, payload={})
    close_session(db, s)

    db.commit()
    return _build_summary(db, s)

def _summary(session) -> Dict[str, Any]:
    items = []
    total = 0
    for li in session.items:
        subtotal = li.unit_price_cents * li.quantity
        total += subtotal
        items.append({
            "product_code": li.product.code,
            "name": li.product.name,
            "unit_price_cents": li.unit_price_cents,
            "quantity": li.quantity,
            "subtotal_cents": subtotal
        })
    return {
        "session_id": str(session.id),
        "status": session.status,
        "started_at": session.started_at,
        "closed_at": session.closed_at,
        "items": items,
        "total_cents": total
    }

def decrement_item(db: Session, session_id: UUID, product_code: str) -> Dict[str, Any]:
    s = _ensure_session_open(db, session_id)
    line = find_line_by_code(db, session_id, product_code)
    if not line:
        raise HTTPException(status_code=404, detail="Item not found in session")
    action = decrement_or_delete_line(db, line)
    append_event(db, session_id, event_type=("decrement" if action == "decrement" else "remove"),
                   source="ui", payload={"product_code": product_code})
    # refresca la sesión para summary consistente
    s = get_session(db, session_id)
    return _summary(s)

