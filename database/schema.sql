-- ======= base =======
CREATE TABLE IF NOT EXISTS station (
  station_id SERIAL PRIMARY KEY,
  name       TEXT NOT NULL,
  area       TEXT,
  is_active  BOOLEAN DEFAULT TRUE
);

-- Renombramos logicalmente "incident" a un evento de visión genérico
-- (puedes dejar el nombre; ahora soporta más tipos)
CREATE TABLE IF NOT EXISTS incident (
  incident_id BIGSERIAL PRIMARY KEY,
  ts          TIMESTAMPTZ NOT NULL,

  -- localización/agrupadores
  station_id  INT REFERENCES station(station_id),
  source_id   INT,
  pipeline_id TEXT,

  -- entidad y semántica
  type        TEXT,   -- THEFT | DETECTION | CROSSING | PRESENCE | PURCHASE ...
  subject     TEXT,   -- product | person | vehicle ...
  rule        TEXT,   -- compat: sigue guardando si lo mandas

  -- objeto detectado
  track_id    INT,
  class_id    INT,
  label       TEXT,
  sku         TEXT,

  -- vínculos/sesión
  session_id  TEXT,   -- ej. checkout_session
  reid        TEXT,   -- huella ReID de persona (opcional)

  -- analytics
  conf        REAL,
  roi         TEXT,
  line        TEXT,

  -- datos extra (bbox/frame u otros)
  extra       JSONB
);

-- índices
CREATE INDEX IF NOT EXISTS idx_incident_ts            ON incident (ts);
CREATE INDEX IF NOT EXISTS idx_incident_station_ts    ON incident (station_id, ts);
CREATE INDEX IF NOT EXISTS idx_incident_type_ts       ON incident (type, ts);
CREATE INDEX IF NOT EXISTS idx_incident_subject_ts    ON incident (subject, ts);
CREATE INDEX IF NOT EXISTS idx_incident_sku_ts        ON incident (sku, ts);

-- tabla de asociaciones entre eventos (p. ej., product CROSSING ↔ person PRESENCE)
CREATE TABLE IF NOT EXISTS association (
  association_id BIGSERIAL PRIMARY KEY,
  a_event_id     BIGINT REFERENCES incident(incident_id) ON DELETE CASCADE,
  b_event_id     BIGINT REFERENCES incident(incident_id) ON DELETE CASCADE,
  link_type      TEXT,          -- ej. 'checkout'
  confidence     REAL,
  created_ts     TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_assoc_events ON association (a_event_id, b_event_id);
