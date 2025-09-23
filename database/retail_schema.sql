-- =========================
-- AI Retail Schema (idempotente)
-- Tablas: zone, visit_session, zone_visit
-- =========================

-- 0) Extensiones útiles (seguras si ya existen)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1) Zonas de la tienda
CREATE TABLE IF NOT EXISTS zone (
  zone_id     SERIAL PRIMARY KEY,
  station_id  INTEGER NOT NULL REFERENCES station(station_id) ON DELETE CASCADE,
  name        TEXT NOT NULL,
  polygon     JSONB NULL,             -- opcional: ROI/forma
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (station_id, name)
);

CREATE INDEX IF NOT EXISTS idx_zone_station ON zone(station_id);

-- 2) Sesión de visita (una persona dentro de la tienda)
CREATE TABLE IF NOT EXISTS visit_session (
  session_id   BIGSERIAL PRIMARY KEY,
  station_id   INTEGER NOT NULL REFERENCES station(station_id) ON DELETE CASCADE,
  source_id    INTEGER NULL,                      -- cámara de entrada (opcional)
  track_key    TEXT NOT NULL,                     -- "{source_id}:{track_id}" (idempotencia)
  ts_enter     TIMESTAMPTZ NOT NULL,              -- entrada a tienda (ENTRY)
  ts_exit      TIMESTAMPTZ NULL,                  -- salida (EXIT / timeout)
  duration_s   INTEGER NULL,                      -- se llena al cerrar (trigger)
  exit_reason  TEXT NULL,                         -- 'line' | 'timeout' | etc.
  reid         TEXT NULL,                         -- si luego hay ReID multi-cámara
  converted    BOOLEAN NOT NULL DEFAULT FALSE,    -- conversión (compra)
  order_id     TEXT NULL,                         -- si enlazas con POS
  amount       NUMERIC(12,2) NULL,                -- monto compra (opcional)
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (track_key)
);

CREATE INDEX IF NOT EXISTS idx_vs_enter           ON visit_session(ts_enter);
CREATE INDEX IF NOT EXISTS idx_vs_exit            ON visit_session(ts_exit);
CREATE INDEX IF NOT EXISTS idx_vs_station_enter   ON visit_session(station_id, ts_enter);
CREATE INDEX IF NOT EXISTS idx_vs_open_sessions   ON visit_session(track_key) WHERE ts_exit IS NULL;
CREATE INDEX IF NOT EXISTS idx_vs_reid            ON visit_session(reid);

-- Trigger: calcular duration_s al asignar ts_exit
CREATE OR REPLACE FUNCTION trg_set_visit_session_duration()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.ts_exit IS NOT NULL THEN
    NEW.duration_s := GREATEST(0, EXTRACT(EPOCH FROM (NEW.ts_exit - NEW.ts_enter))::int);
  END IF;
  RETURN NEW;
END$$;

DROP TRIGGER IF EXISTS set_visit_session_duration ON visit_session;
CREATE TRIGGER set_visit_session_duration
BEFORE INSERT OR UPDATE OF ts_exit ON visit_session
FOR EACH ROW EXECUTE FUNCTION trg_set_visit_session_duration();

-- 3) Visitas por zona (dwell dentro de una sesión)
CREATE TABLE IF NOT EXISTS zone_visit (
  zone_visit_id BIGSERIAL PRIMARY KEY,
  session_id    BIGINT NOT NULL REFERENCES visit_session(session_id) ON DELETE CASCADE,
  zone_id       INTEGER NOT NULL REFERENCES zone(zone_id) ON DELETE CASCADE,
  ts_enter      TIMESTAMPTZ NOT NULL,
  ts_exit       TIMESTAMPTZ NULL,
  dwell_s       INTEGER NULL,                      -- se llena al cerrar (trigger)
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  -- Evita duplicar aperturas idénticas de la misma zona en la misma sesión
  UNIQUE (session_id, zone_id, ts_enter)
);

CREATE INDEX IF NOT EXISTS idx_zv_session     ON zone_visit(session_id);
CREATE INDEX IF NOT EXISTS idx_zv_zone        ON zone_visit(zone_id);
CREATE INDEX IF NOT EXISTS idx_zv_enter       ON zone_visit(ts_enter);
CREATE INDEX IF NOT EXISTS idx_zv_open        ON zone_visit(session_id, zone_id) WHERE ts_exit IS NULL;

-- Trigger: calcular dwell_s al asignar ts_exit
CREATE OR REPLACE FUNCTION trg_set_zone_visit_dwell()
RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.ts_exit IS NOT NULL THEN
    NEW.dwell_s := GREATEST(0, EXTRACT(EPOCH FROM (NEW.ts_exit - NEW.ts_enter))::int);
  END IF;
  RETURN NEW;
END$$;

DROP TRIGGER IF EXISTS set_zone_visit_dwell ON zone_visit;
CREATE TRIGGER set_zone_visit_dwell
BEFORE INSERT OR UPDATE OF ts_exit ON zone_visit
FOR EACH ROW EXECUTE FUNCTION trg_set_zone_visit_dwell();

-- 4) (Opcional) Zonas de ejemplo por tienda 1 — coméntalo si no aplica
-- INSERT INTO zone (station_id, name) VALUES
--   (1, 'Electronics'),
--   (1, 'Grocery'),
--   (1, 'Clothing'),
--   (1, 'Beauty')
-- ON CONFLICT DO NOTHING;
