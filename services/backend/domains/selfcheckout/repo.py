# services/backend/domains/self_checkout/repo.py
from typing import Optional, List
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from sqlalchemy import and_

from .models import SCSession, SCProduct, SCLineItem, SCEvent

from uuid import UUID
from domains.selfcheckout.models import SCStation, SCSession, SCLineItem, SCProduct, SCEvent
from datetime import datetime


def bind_station_session(db: Session, station_id: str, session_id: UUID) -> bool:
    st = db.query(SCStation).filter_by(id=station_id).first()
    if not st:
        st = SCStation(id=station_id, current_session_id=session_id)
        db.add(st)
    else:
        # protección opcional: si ya hay una sesión abierta ligada, no rebindear
        if st.current_session_id and st.current_session_id != session_id:
            # aquí podrías verificar el estado de la sesión actual y sólo permitir si está 'closed'
            pass
        st.current_session_id = session_id
    db.commit()
    return True

def get_station_current_session(db: Session, station_id: str) -> Optional[UUID]:
    st = db.query(SCStation).filter(SCStation.id == station_id).first()
    if not st or not st.current_session_id:
        return None
    return st.current_session_id

# -----------------------------------------------------------------------------
# Sesiones (carritos)
# -----------------------------------------------------------------------------
def create_session(db: Session) -> SCSession:
    """
    Crea una sesión de self-checkout (carrito) en estado 'open'.
    Commit aquí es intencional para devolver un objeto con id estable.
    """
    s = SCSession()  # status='open' por defecto (models.py)
    db.add(s)
    db.commit()      # aseguramos ID persistido
    db.refresh(s)    # refrescamos para traer valores de BD (id, timestamps)
    return s

def get_session(db: Session, session_id: UUID) -> Optional[SCSession]:
    return db.query(SCSession).options(
        joinedload(SCSession.items).joinedload(SCLineItem.product)
    ).filter(SCSession.id == session_id).first()

def find_line_by_code(db: Session, session_id: UUID, product_code: str) -> Optional[SCLineItem]:
    return db.query(SCLineItem).join(SCProduct, SCProduct.id == SCLineItem.product_id)\
        .filter(and_(SCLineItem.session_id == session_id, SCProduct.code == product_code))\
        .first()


# -----------------------------------------------------------------------------
# Catálogo de productos
# -----------------------------------------------------------------------------
def get_or_create_product(db: Session, code: str, name: str, unit_price_cents: int) -> SCProduct:
    """
    Busca un producto por 'code'. Si no existe, lo crea 'on the fly'.
    NOTA: no hacemos commit aquí; el commit lo hace el servicio.
    """
    prod = db.query(SCProduct).filter(SCProduct.code == code).first()
    if prod:
        # Si ya existe, devolvemos el existente (no pisamos nombre/precio aquí).
        # Si quieres permitir actualización de nombre/precio, hazlo en service.py.
        return prod

    prod = SCProduct(code=code, name=name, unit_price_cents=unit_price_cents)
    db.add(prod)
    db.flush()  # necesitamos el id del producto para usarlo en line items antes del commit
    return prod


# -----------------------------------------------------------------------------
# Líneas de carrito
# -----------------------------------------------------------------------------
def get_line_item(db: Session, session_id, product_id) -> Optional[SCLineItem]:
    """Obtiene la línea (renglón) de un producto dentro de una sesión."""
    return (
        db.query(SCLineItem)
          .filter(SCLineItem.session_id == session_id,
                  SCLineItem.product_id == product_id)
          .first()
    )

def upsert_increment_line_item(db: Session, session_id, product: SCProduct, unit_price_cents: int) -> SCLineItem:
    """
    Sube la cantidad de un producto en el carrito (+1) o crea la línea si no existe.
    No hace commit: sólo 'flush' (el servicio controla la transacción).
    """
    li = get_line_item(db, session_id, product.id)
    if li:
        # Estrategia: mantener el unit_price_cents original de la línea
        # (para "congelar" el precio al primer escaneo). Si quieres sobreescribir,
        # podrías reasignar li.unit_price_cents = unit_price_cents.
        li.quantity += 1
    else:
        li = SCLineItem(
            session_id=session_id,
            product_id=product.id,
            unit_price_cents=unit_price_cents,
            quantity=1
        )
        db.add(li)
    db.flush()  # asegura id y estado sincronizado con la sesión actual
    return li

def decrement_or_remove_line_item(db: Session, session_id, product: SCProduct, dec_qty: int = 1) -> Optional[SCLineItem]:
    """
    Resta 'dec_qty' a la cantidad de la línea; si llega a 0, la elimina.
    """
    li = get_line_item(db, session_id, product.id)
    if not li:
        return None

    li.quantity -= dec_qty
    if li.quantity <= 0:
        db.delete(li)
        db.flush()
        return None

    db.flush()
    return li

def list_line_items(db: Session, session_id) -> List[SCLineItem]:
    """Devuelve todas las líneas del carrito para esa sesión."""
    return (
        db.query(SCLineItem)
          .filter(SCLineItem.session_id == session_id)
          .all()
    )


# -----------------------------------------------------------------------------
# Eventos (auditoría + idempotencia)
# -----------------------------------------------------------------------------
def insert_event(db: Session, session_id, event_type: str, source: str,
                 idempotency_key: Optional[str], payload: dict) -> SCEvent:
    """
    Inserta un evento en la bitácora (scan/decrement/remove/close/cancel).
    No hace commit: lo hace el servicio.
    """
    ev = SCEvent(
        session_id=session_id,
        event_type=event_type,
        source=source,
        idempotency_key=idempotency_key,
        payload=payload
    )
    db.add(ev)
    db.flush()  # obtenemos id del evento si se necesita
    return ev

def has_idempotent_event(db: Session, session_id, idem_key: Optional[str]) -> bool:
    """
    ¿Ya existe un evento con esta idempotency_key en la sesión?
    Úsalo antes de insertar para evitar duplicados por frames repetidos.
    """
    if not idem_key:
        return False
    count = (
        db.query(func.count(SCEvent.id))
          .filter(SCEvent.session_id == session_id,
                  SCEvent.idempotency_key == idem_key)
          .scalar()
    )
    return bool(count)


# -----------------------------------------------------------------------------
# Agregaciones
# -----------------------------------------------------------------------------
def compute_total_cents(db: Session, session_id) -> int:
    """Suma unit_price_cents * quantity de todas las líneas del carrito."""
    total = (
        db.query(func.sum(SCLineItem.unit_price_cents * SCLineItem.quantity))
          .filter(SCLineItem.session_id == session_id)
          .scalar()
    )
    return int(total or 0)

def close_session(db: Session, session: SCSession) -> None:
    """
    Cambia la sesión a 'closed' y setea closed_at.
    Flush: el commit lo define la capa de servicio.
    """
    from datetime import datetime
    session.status = "closed"
    session.closed_at = datetime.utcnow()
    db.flush()


def decrement_or_delete_line(db: Session, line: SCLineItem) -> str:
    """
    Resta 1 a la cantidad; si queda 0, elimina la línea.
    Return: "decrement" o "remove"
    """
    if line.quantity > 1:
        line.quantity -= 1
        db.add(line)
        action = "decrement"
    else:
        db.delete(line)
        action = "remove"
    db.commit()
    return action

def remove_line(db: Session, line: SCLineItem) -> None:
    db.delete(line)
    db.commit()

def append_event(db: Session, session_id: UUID, event_type: str, source: str, payload: dict, idem: Optional[str] = None):
    ev = SCEvent(
        session_id=session_id,
        event_type=event_type,
        source=source,
        idempotency_key=idem,
        payload=payload,
        created_at=datetime.utcnow()
    )
    db.add(ev)
    db.commit()