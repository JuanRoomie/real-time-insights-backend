-- ===== Test AI Retail Flow (idempotente) =====

-- 0) Asegura una zona base (station_id=1)
INSERT INTO zone (station_id, name)
VALUES (1, 'Electronics')
ON CONFLICT DO NOTHING;

-- 1) Abre una sesión de visita (track_key único con timestamp)
WITH new_session AS (
  INSERT INTO visit_session (station_id, source_id, track_key, ts_enter)
  VALUES (
    1,
    0,
    'demo:' || EXTRACT(EPOCH FROM clock_timestamp())::bigint,
    clock_timestamp()
  )
  RETURNING session_id, ts_enter
),
z AS (
  SELECT zone_id FROM zone WHERE station_id=1 AND name='Electronics'
)
-- 2) Entra a la zona inmediatamente
INSERT INTO zone_visit (session_id, zone_id, ts_enter)
SELECT s.session_id, z.zone_id, s.ts_enter
FROM new_session s, z;

-- 3) Sale de la zona a los 5 minutos (calcula dwell_s por trigger)
UPDATE zone_visit zv
SET ts_exit = zv.ts_enter + INTERVAL '5 minutes'
WHERE zv.ts_exit IS NULL
  AND zv.session_id IN (
    SELECT session_id FROM visit_session
    WHERE track_key LIKE 'demo:%'
    ORDER BY session_id DESC
    LIMIT 1
  )
RETURNING zone_visit_id, ts_enter, ts_exit, dwell_s;

-- 4) Sale de la tienda a los 20 minutos (calcula duration_s por trigger)
UPDATE visit_session
SET ts_exit     = ts_enter + INTERVAL '20 minutes',
    exit_reason = 'line'
WHERE session_id = (
  SELECT session_id
  FROM visit_session
  WHERE track_key LIKE 'demo:%' AND ts_exit IS NULL
  ORDER BY session_id DESC
  LIMIT 1
)
RETURNING session_id, track_key, ts_enter, ts_exit, duration_s, exit_reason;


-- 5) Vistas finales (última sesión “demo”)
--    (a) Sesión
SELECT session_id, track_key, ts_enter, ts_exit, duration_s, exit_reason
FROM visit_session
WHERE track_key LIKE 'demo:%'
ORDER BY session_id DESC
LIMIT 1;

--    (b) Zone visits
SELECT zv.zone_visit_id, z.name, zv.ts_enter, zv.ts_exit, zv.dwell_s
FROM zone_visit zv
JOIN zone z ON z.zone_id = zv.zone_id
WHERE zv.session_id = (
  SELECT session_id FROM visit_session
  WHERE track_key LIKE 'demo:%'
  ORDER BY session_id DESC
  LIMIT 1
)
ORDER BY zv.zone_visit_id DESC;
