# backend/services/backend/domains/retail/router.py
from typing import Optional
from datetime import datetime
import json

from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from core.db import get_db  # usamos la Session de SQLAlchemy

router = APIRouter(prefix="/retail", tags=["retail"])

def _to_dt(ts: str) -> datetime:
    try:
        from datetime import datetime as dt
        return dt.fromisoformat(ts.replace("Z", "+00:00"))
    except Exception:
        try:
            return datetime.utcfromtimestamp(float(ts))
        except Exception:
            return datetime.min

@router.post("/ingest", status_code=202)
def ingest(
    payload: dict = Body(...),
    source: Optional[str] = None,
    db: Session = Depends(get_db),
):
    try:
        db.execute(
            text("""
                INSERT INTO retail.raw_event (source, payload)
                VALUES (:source, CAST(:payload AS jsonb))
            """),
            {"source": source, "payload": json.dumps(payload)},
        )
        db.commit()
        return {"ok": True}
    except SQLAlchemyError as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Ingest error: {e}") from e

@router.get("/analytics/overview")
def analytics_overview(
    store: str,
    from_ts: str,
    to_ts: str,
    db: Session = Depends(get_db),
):
    dt_from = _to_dt(from_ts)
    dt_to = _to_dt(to_ts)

    q = text("""
        WITH sess AS (
            SELECT * FROM retail.v_sessions
            WHERE tienda_ref = :store
            AND start_ts >= :from_ts
            AND start_ts <  :to_ts
        ),
        zone AS (
            SELECT z.*
            FROM retail.v_zone_dwell z
            JOIN sess s ON s.raw_id = z.raw_id
        ),
        hourly AS (
            SELECT date_trunc('hour', start_ts) AS hour, COUNT(*)::INT AS visits
            FROM sess GROUP BY date_trunc('hour', start_ts)
        ),
        zone_agg AS (
            SELECT
            roi,
            COUNT(*)::INT AS visits,
            AVG(dwell_sec_roi)::FLOAT8 AS avg_dwell_sec
            FROM zone
            WHERE roi IS NOT NULL
            GROUP BY roi
        )
        SELECT
            (SELECT COUNT(*)::INT FROM sess) AS visitors,
            COALESCE((SELECT AVG(dwell_sec)::FLOAT8 FROM sess), 0) AS avg_dwell_sec,
            COALESCE((
            SELECT json_agg(json_build_object('hour', hour, 'visits', visits) ORDER BY hour)
            FROM hourly
            ), '[]'::json) AS peak_hours,
            COALESCE((
            SELECT json_agg(
                json_build_object('zone', roi, 'visits', visits, 'avgDwellSec', avg_dwell_sec)
                ORDER BY visits DESC
            )
            FROM zone_agg
            ), '[]'::json) AS zone_performance
        """)
    try:
        row = db.execute(q, {"store": store, "from_ts": dt_from, "to_ts": dt_to}).fetchone()
        return {
            "visitors": row[0],
            "avgDwellSec": row[1],
            "peakHours": row[2],
            "zonePerformance": row[3],
        }
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}") from e


@router.get("/analytics/top-products")
def analytics_top_products(store: str, from_ts: str, to_ts: str, db: Session = Depends(get_db)):
    dt_from = _to_dt(from_ts)
    dt_to   = _to_dt(to_ts)

    # Soporta productos como ARREGLO y como OBJETO
    q = text("""
      WITH sess AS (
        SELECT * FROM retail.v_sessions
        WHERE tienda_ref = :store
          AND start_ts >= :from_ts
          AND start_ts <  :to_ts
      ),
      src AS (
        SELECT e.*
        FROM retail.raw_event e
        JOIN sess s ON s.raw_id = e.id
      ),
      -- Caso 1: productos como ARREGLO de objetos [{name/nombre/sku, qty}]
      prod_array AS (
        SELECT
          COALESCE(p->>'name', p->>'nombre', p->>'sku', 'Unknown') AS product,
          COALESCE(
            CASE
              WHEN jsonb_typeof(p->'qty') = 'number' THEN (p->>'qty')::int
              WHEN jsonb_typeof(p->'qty') = 'string' THEN NULLIF(p->>'qty','')::int
              ELSE NULL
            END,
            1
          ) AS qty
        FROM src
        CROSS JOIN LATERAL jsonb_array_elements(
          COALESCE(src.payload #> '{cliente,productos}', '[]'::jsonb)
        ) AS p
        WHERE jsonb_typeof(COALESCE(src.payload #> '{cliente,productos}', '[]'::jsonb)) = 'array'
      ),
      -- Caso 2: productos como OBJETO { "16": 1, "XYZ": 3 }
      prod_object AS (
        SELECT
          (kv).key                              AS product,
          COALESCE(((kv).value)::text::int, 1)  AS qty
        FROM src
        CROSS JOIN LATERAL jsonb_each(
          COALESCE(src.payload #> '{cliente,productos}', '{}'::jsonb)
        ) AS kv
        WHERE jsonb_typeof(COALESCE(src.payload #> '{cliente,productos}', '{}'::jsonb)) = 'object'
      ),
      prod AS (
        SELECT * FROM prod_array
        UNION ALL
        SELECT * FROM prod_object
      ),
      agg AS (
        SELECT product, SUM(qty)::int AS qty
        FROM prod
        GROUP BY product
        ORDER BY qty DESC
        LIMIT 5
      )
      SELECT COALESCE(
        (SELECT json_agg(json_build_object('product', product, 'qty', qty) ORDER BY qty DESC) FROM agg),
        '[]'::json
      ) AS items;
    """)

    try:
        row = db.execute(q, {"store": store, "from_ts": dt_from, "to_ts": dt_to}).fetchone()
        return {"items": row[0]}
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}") from e


@router.get("/analytics/demographics")
def analytics_demographics(store: str, from_ts: str, to_ts: str, db: Session = Depends(get_db)):
    dt_from = _to_dt(from_ts)
    dt_to   = _to_dt(to_ts)

    q = text("""
      WITH sess AS (
        SELECT *
        FROM retail.v_sessions
        WHERE tienda_ref = :store
          AND start_ts >= :from_ts
          AND start_ts <  :to_ts
      ),
      gender_agg AS (
        SELECT
          CASE
            WHEN lower(COALESCE(cliente_genero, '')) IN ('m','male','masculino') THEN 'male'
            WHEN lower(COALESCE(cliente_genero, '')) IN ('f','female','femenino') THEN 'female'
            ELSE 'other'
          END AS g,
          COUNT(*)::int AS c
        FROM sess
        GROUP BY 1
      ),
      age_agg AS (
        SELECT COALESCE(NULLIF(cliente_rango_edad,''), 'unknown') AS bucket,
               COUNT(*)::int AS count
        FROM sess
        GROUP BY 1
      )
      SELECT
        json_build_object(
          'male',   COALESCE((SELECT c FROM gender_agg WHERE g='male'),   0),
          'female', COALESCE((SELECT c FROM gender_agg WHERE g='female'), 0),
          'other',  COALESCE((SELECT c FROM gender_agg WHERE g='other'),  0)
        ) AS genders,
        COALESCE(
          (SELECT json_agg(json_build_object('bucket', bucket, 'count', count) ORDER BY bucket) FROM age_agg),
          '[]'::json
        ) AS ages;
    """)

    try:
        row = db.execute(q, {"store": store, "from_ts": dt_from, "to_ts": dt_to}).fetchone()
        return {"genders": row[0], "ages": row[1]}
    except SQLAlchemyError as e:
        raise HTTPException(status_code=500, detail=f"DB error: {e}") from e

@router.get("/stores")
def list_stores(db: Session = Depends(get_db), q: str | None = None):
    sql = """
      WITH s AS (
        SELECT
          e.tienda_ref,
          -- intenta sacar el nombre desde el JSON si no está en la columna
          COALESCE(MAX(e.tienda_nombre),
                   MAX(NULLIF((e.payload #>> '{tienda,nombre}'),''))) AS tienda_nombre,
          COUNT(*)::int AS sessions
        FROM retail.raw_event e
        GROUP BY e.tienda_ref
      )
      SELECT tienda_ref, tienda_nombre, sessions FROM s
    """
    params = {}
    if q:
      sql += " WHERE tienda_ref ILIKE :q OR tienda_nombre ILIKE :q"
      params["q"] = f"%{q}%"
    sql += " ORDER BY tienda_ref"

    rows = db.execute(text(sql), params).fetchall()
    items = [{"value": r[0], "label": r[1] or r[0], "sessions": r[2]} for r in rows if r[0] is not None]
    return {"items": items}
