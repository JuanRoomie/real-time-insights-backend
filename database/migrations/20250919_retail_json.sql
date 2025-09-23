-- ===== Reemplaza vistas usando CROSS JOIN LATERAL + WITH ORDINALITY =====

-- Sesiones (una fila por documento/cliente)
CREATE OR REPLACE VIEW retail.v_sessions AS
WITH puntos AS (
  SELECT
    e.id AS raw_id,
    e.tienda_ref,
    e.tienda_nombre,
    e.cliente_id,
    e.cliente_genero,
    e.cliente_rango_edad,
    (r.elem->>'tstamp')::timestamptz AS tstamp,
    NULLIF(r.elem->>'roi','')        AS roi
  FROM retail.raw_event e
  CROSS JOIN LATERAL jsonb_array_elements(e.payload #> '{cliente,ruta}') WITH ORDINALITY AS r(elem, ord)
)
SELECT
  raw_id,
  tienda_ref,
  tienda_nombre,
  cliente_id,
  cliente_genero,
  cliente_rango_edad,
  MIN(tstamp) AS start_ts,
  MAX(tstamp) AS end_ts,
  EXTRACT(EPOCH FROM (MAX(tstamp) - MIN(tstamp)))::FLOAT8 AS dwell_sec,
  ARRAY(
    SELECT DISTINCT r2.roi
    FROM puntos r2
    WHERE r2.raw_id = p.raw_id AND r2.roi IS NOT NULL
  ) AS rois
FROM puntos p
GROUP BY raw_id, tienda_ref, tienda_nombre, cliente_id, cliente_genero, cliente_rango_edad;

-- Dwell por ROI (suma del tiempo entre puntos consecutivos asignado al ROI actual)
CREATE OR REPLACE VIEW retail.v_zone_dwell AS
WITH puntos AS (
  SELECT
    e.id AS raw_id,
    e.tienda_ref,
    r.ord,
    (r.elem->>'tstamp')::timestamptz AS tstamp,
    NULLIF(r.elem->>'roi','')        AS roi
  FROM retail.raw_event e
  CROSS JOIN LATERAL jsonb_array_elements(e.payload #> '{cliente,ruta}') WITH ORDINALITY AS r(elem, ord)
),
rangos AS (
  SELECT
    raw_id,
    tienda_ref,
    roi,
    tstamp AS t0,
    LEAD(tstamp) OVER (PARTITION BY raw_id ORDER BY ord) AS t1
  FROM puntos
)
SELECT
  raw_id,
  tienda_ref,
  roi,
  SUM(GREATEST(0, EXTRACT(EPOCH FROM (COALESCE(t1, t0) - t0))))::FLOAT8 AS dwell_sec_roi
FROM rangos
WHERE roi IS NOT NULL
GROUP BY raw_id, tienda_ref, roi;

-- Vistas de métricas
CREATE OR REPLACE VIEW retail.v_hourly_visits AS
SELECT
  tienda_ref,
  date_trunc('hour', start_ts) AS hour,
  COUNT(*)::INT AS visits
FROM retail.v_sessions
GROUP BY tienda_ref, date_trunc('hour', start_ts);

CREATE OR REPLACE VIEW retail.v_overview AS
SELECT
  tienda_ref,
  COUNT(*)::INT AS visitors,
  COALESCE(AVG(dwell_sec), 0)::FLOAT8 AS avg_dwell_sec
FROM retail.v_sessions
GROUP BY tienda_ref;

CREATE OR REPLACE VIEW retail.v_zone_performance AS
SELECT
  z.tienda_ref,
  z.roi AS zone,
  COUNT(*)::INT AS visits,
  COALESCE(AVG(z.dwell_sec_roi), 0)::FLOAT8 AS avg_dwell_sec
FROM retail.v_zone_dwell z
GROUP BY z.tienda_ref, z.roi;
