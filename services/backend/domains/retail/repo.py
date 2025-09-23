# services/backend/domains/retail/repo.py
from typing import Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import text

def resolve_station_id(db: Session, station_name: Optional[str]) -> Optional[int]:
    if not station_name:
        return None
    row = db.execute(text("""
        SELECT station_id FROM station WHERE name = :name
    """), {"name": station_name}).fetchone()
    return row[0] if row else None

def resolve_zone_id(db: Session, station_id: int, zone_name: str) -> Optional[int]:
    row = db.execute(text("""
        SELECT zone_id FROM zone WHERE station_id = :sid AND name = :zname
    """), {"sid": station_id, "zname": zone_name}).fetchone()
    return row[0] if row else None

def _session_by_track_key(db: Session, track_key: str):
    return db.execute(text("""
        SELECT session_id, ts_enter, ts_exit
        FROM visit_session
        WHERE track_key = :tkey
        ORDER BY session_id DESC
        LIMIT 1
    """), {"tkey": track_key}).fetchone()

def upsert_session_on_enter(
    db: Session, station_id: int, source_id: int, track_key: str, ts_enter: datetime, reid: Optional[str]
) -> int:
    # si ya existe sesión abierta, no duplica; si existe cerrada, crea nueva
    row = _session_by_track_key(db, track_key)
    if row and row.ts_exit is None:
        return row.session_id

    res = db.execute(text("""
        INSERT INTO visit_session (station_id, source_id, track_key, ts_enter, reid)
        VALUES (:sid, :src, :tkey, :ts_enter, :reid)
        RETURNING session_id
    """), {"sid": station_id, "src": source_id, "tkey": track_key, "ts_enter": ts_enter, "reid": reid}).fetchone()
    db.commit()
    return res.session_id

def close_session_on_exit(
    db: Session, track_key: str, ts_exit: datetime, exit_reason: str
) -> int:
    row = _session_by_track_key(db, track_key)
    if not row:
        # sesión no encontrada; puedes optar por crear una “fantasma” o ignorar
        raise ValueError(f"no session for track_key={track_key}")
    if row.ts_exit is not None:
        return row.session_id  # ya cerrada

    # cierra zone_visits abiertas de esa sesión
    db.execute(text("""
        UPDATE zone_visit
        SET ts_exit = :ts_exit
        WHERE session_id = :sid AND ts_exit IS NULL
    """), {"sid": row.session_id, "ts_exit": ts_exit})

    # cierra la sesión
    res = db.execute(text("""
        UPDATE visit_session
        SET ts_exit = :ts_exit, exit_reason = :reason
        WHERE session_id = :sid AND ts_exit IS NULL
        RETURNING session_id
    """), {"sid": row.session_id, "ts_exit": ts_exit, "reason": exit_reason}).fetchone()
    db.commit()
    return res.session_id

def open_zone_visit(db: Session, track_key: str, zone_id: int, ts_enter: datetime) -> int:
    row = _session_by_track_key(db, track_key)
    if not row or row.ts_exit is not None:
        raise ValueError("no open session for zone_enter")

    # evita duplicar apertura si ya hay una visita abierta a esa zona
    exists = db.execute(text("""
        SELECT zone_visit_id FROM zone_visit
        WHERE session_id = :sid AND zone_id = :zid AND ts_exit IS NULL
        ORDER BY zone_visit_id DESC LIMIT 1
    """), {"sid": row.session_id, "zid": zone_id}).fetchone()
    if exists:
        return exists.zone_visit_id

    zv = db.execute(text("""
        INSERT INTO zone_visit (session_id, zone_id, ts_enter)
        VALUES (:sid, :zid, :ts)
        RETURNING zone_visit_id
    """), {"sid": row.session_id, "zid": zone_id, "ts": ts_enter}).fetchone()
    db.commit()
    return zv.zone_visit_id

def close_zone_visit(db: Session, track_key: str, zone_id: int, ts_exit: datetime) -> int:
    row = _session_by_track_key(db, track_key)
    if not row:
        raise ValueError("no session for zone_exit")

    # Cierra SOLO la última zone_visit abierta (si existieran múltiples)
    zv = db.execute(text("""
        UPDATE zone_visit
        SET ts_exit = :ts
        WHERE zone_visit_id = (
          SELECT zone_visit_id
          FROM zone_visit
          WHERE session_id = :sid
            AND zone_id    = :zid
            AND ts_exit IS NULL
          ORDER BY zone_visit_id DESC
          LIMIT 1
        )
        RETURNING zone_visit_id
    """), {"sid": row.session_id, "zid": zone_id, "ts": ts_exit}).fetchone()

    if not zv:
        # no había visita abierta; puedes ignorar o registrar como inconsistencia
        raise ValueError("no open zone_visit to close")

    db.commit()
    return zv.zone_visit_id


def mark_converted(db: Session, track_key: str, order_id: Optional[str], amount: Optional[float]) -> int:
    row = _session_by_track_key(db, track_key)
    if not row:
        raise ValueError("no session for conversion")
    res = db.execute(text("""
        UPDATE visit_session
        SET converted = TRUE,
            order_id  = COALESCE(:oid, order_id),
            amount    = COALESCE(:amt, amount)
        WHERE session_id = :sid
        RETURNING session_id
    """), {"sid": row.session_id, "oid": order_id, "amt": amount}).fetchone()
    db.commit()
    return res.session_id
