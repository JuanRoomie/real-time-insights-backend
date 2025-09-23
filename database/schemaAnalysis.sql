--
-- PostgreSQL database dump
--

\restrict cFh9CfGEKdEj820oys6vfya7rKliQfTEvbphpqbe34r6T1yaJWDs9P7pZzyIj05

-- Dumped from database version 15.14 (Debian 15.14-1.pgdg13+1)
-- Dumped by pg_dump version 15.14 (Debian 15.14-1.pgdg13+1)

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: retail; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA retail;


--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA public;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner: -
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


--
-- Name: trg_set_visit_session_duration(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.trg_set_visit_session_duration() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  IF NEW.ts_exit IS NOT NULL THEN
    NEW.duration_s := GREATEST(0, EXTRACT(EPOCH FROM (NEW.ts_exit - NEW.ts_enter))::int);
  END IF;
  RETURN NEW;
END$$;


--
-- Name: trg_set_zone_visit_dwell(); Type: FUNCTION; Schema: public; Owner: -
--

CREATE FUNCTION public.trg_set_zone_visit_dwell() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
  IF NEW.ts_exit IS NOT NULL THEN
    NEW.dwell_s := GREATEST(0, EXTRACT(EPOCH FROM (NEW.ts_exit - NEW.ts_enter))::int);
  END IF;
  RETURN NEW;
END$$;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: association; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.association (
    association_id bigint NOT NULL,
    a_event_id bigint,
    b_event_id bigint,
    link_type text,
    confidence real,
    created_ts timestamp with time zone DEFAULT now()
);


--
-- Name: association_association_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.association_association_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: association_association_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.association_association_id_seq OWNED BY public.association.association_id;


--
-- Name: incident; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.incident (
    incident_id bigint NOT NULL,
    ts timestamp with time zone NOT NULL,
    station_id integer,
    source_id integer,
    track_id integer,
    class_id integer,
    label text,
    conf real,
    rule text NOT NULL,
    roi text,
    line text,
    extra jsonb,
    pipeline_id text,
    type text,
    subject text,
    sku text,
    session_id text,
    reid text
);


--
-- Name: incident_incident_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.incident_incident_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: incident_incident_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.incident_incident_id_seq OWNED BY public.incident.incident_id;


--
-- Name: station; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.station (
    station_id integer NOT NULL,
    name text NOT NULL,
    area text,
    is_active boolean DEFAULT true
);


--
-- Name: station_station_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.station_station_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: station_station_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.station_station_id_seq OWNED BY public.station.station_id;


--
-- Name: visit_session; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.visit_session (
    session_id bigint NOT NULL,
    station_id integer NOT NULL,
    source_id integer,
    track_key text NOT NULL,
    ts_enter timestamp with time zone NOT NULL,
    ts_exit timestamp with time zone,
    duration_s integer,
    exit_reason text,
    reid text,
    converted boolean DEFAULT false NOT NULL,
    order_id text,
    amount numeric(12,2),
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: visit_session_session_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.visit_session_session_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: visit_session_session_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.visit_session_session_id_seq OWNED BY public.visit_session.session_id;


--
-- Name: zone; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.zone (
    zone_id integer NOT NULL,
    station_id integer NOT NULL,
    name text NOT NULL,
    polygon jsonb,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: zone_visit; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.zone_visit (
    zone_visit_id bigint NOT NULL,
    session_id bigint NOT NULL,
    zone_id integer NOT NULL,
    ts_enter timestamp with time zone NOT NULL,
    ts_exit timestamp with time zone,
    dwell_s integer,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


--
-- Name: zone_visit_zone_visit_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.zone_visit_zone_visit_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: zone_visit_zone_visit_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.zone_visit_zone_visit_id_seq OWNED BY public.zone_visit.zone_visit_id;


--
-- Name: zone_zone_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.zone_zone_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: zone_zone_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.zone_zone_id_seq OWNED BY public.zone.zone_id;


--
-- Name: raw_event; Type: TABLE; Schema: retail; Owner: -
--

CREATE TABLE retail.raw_event (
    id bigint NOT NULL,
    received_at timestamp with time zone DEFAULT now() NOT NULL,
    source text,
    schema_version text DEFAULT 'v1'::text,
    payload jsonb NOT NULL,
    tienda_ref text GENERATED ALWAYS AS ((payload #>> '{tienda,ref}'::text[])) STORED,
    tienda_id_txt text GENERATED ALWAYS AS ((payload #>> '{tienda,_id}'::text[])) STORED,
    tienda_nombre text GENERATED ALWAYS AS ((payload #>> '{tienda,nombre}'::text[])) STORED,
    cliente_id text GENERATED ALWAYS AS ((payload #>> '{cliente,_id}'::text[])) STORED,
    cliente_genero text GENERATED ALWAYS AS ((payload #>> '{cliente,genero}'::text[])) STORED,
    cliente_rango_edad text GENERATED ALWAYS AS ((payload #>> '{cliente,rango_edad}'::text[])) STORED,
    payload_hash text GENERATED ALWAYS AS (md5((payload)::text)) STORED
);


--
-- Name: raw_event_id_seq; Type: SEQUENCE; Schema: retail; Owner: -
--

CREATE SEQUENCE retail.raw_event_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: raw_event_id_seq; Type: SEQUENCE OWNED BY; Schema: retail; Owner: -
--

ALTER SEQUENCE retail.raw_event_id_seq OWNED BY retail.raw_event.id;


--
-- Name: v_sessions; Type: VIEW; Schema: retail; Owner: -
--

CREATE VIEW retail.v_sessions AS
 WITH puntos AS (
         SELECT e.id AS raw_id,
            e.tienda_ref,
            e.tienda_nombre,
            e.cliente_id,
            e.cliente_genero,
            e.cliente_rango_edad,
            ((r.elem ->> 'tstamp'::text))::timestamp with time zone AS tstamp,
            NULLIF((r.elem ->> 'roi'::text), ''::text) AS roi
           FROM (retail.raw_event e
             CROSS JOIN LATERAL jsonb_array_elements((e.payload #> '{cliente,ruta}'::text[])) WITH ORDINALITY r(elem, ord))
        )
 SELECT p.raw_id,
    p.tienda_ref,
    p.tienda_nombre,
    p.cliente_id,
    p.cliente_genero,
    p.cliente_rango_edad,
    min(p.tstamp) AS start_ts,
    max(p.tstamp) AS end_ts,
    (EXTRACT(epoch FROM (max(p.tstamp) - min(p.tstamp))))::double precision AS dwell_sec,
    ARRAY( SELECT DISTINCT r2.roi
           FROM puntos r2
          WHERE ((r2.raw_id = p.raw_id) AND (r2.roi IS NOT NULL))) AS rois
   FROM puntos p
  GROUP BY p.raw_id, p.tienda_ref, p.tienda_nombre, p.cliente_id, p.cliente_genero, p.cliente_rango_edad;


--
-- Name: v_hourly_visits; Type: VIEW; Schema: retail; Owner: -
--

CREATE VIEW retail.v_hourly_visits AS
 SELECT v_sessions.tienda_ref,
    date_trunc('hour'::text, v_sessions.start_ts) AS hour,
    (count(*))::integer AS visits
   FROM retail.v_sessions
  GROUP BY v_sessions.tienda_ref, (date_trunc('hour'::text, v_sessions.start_ts));


--
-- Name: v_overview; Type: VIEW; Schema: retail; Owner: -
--

CREATE VIEW retail.v_overview AS
 SELECT v_sessions.tienda_ref,
    (count(*))::integer AS visitors,
    COALESCE(avg(v_sessions.dwell_sec), (0)::double precision) AS avg_dwell_sec
   FROM retail.v_sessions
  GROUP BY v_sessions.tienda_ref;


--
-- Name: v_zone_dwell; Type: VIEW; Schema: retail; Owner: -
--

CREATE VIEW retail.v_zone_dwell AS
 WITH puntos AS (
         SELECT e.id AS raw_id,
            e.tienda_ref,
            r.ord,
            ((r.elem ->> 'tstamp'::text))::timestamp with time zone AS tstamp,
            NULLIF((r.elem ->> 'roi'::text), ''::text) AS roi
           FROM (retail.raw_event e
             CROSS JOIN LATERAL jsonb_array_elements((e.payload #> '{cliente,ruta}'::text[])) WITH ORDINALITY r(elem, ord))
        ), rangos AS (
         SELECT puntos.raw_id,
            puntos.tienda_ref,
            puntos.roi,
            puntos.tstamp AS t0,
            lead(puntos.tstamp) OVER (PARTITION BY puntos.raw_id ORDER BY puntos.ord) AS t1
           FROM puntos
        )
 SELECT rangos.raw_id,
    rangos.tienda_ref,
    rangos.roi,
    (sum(GREATEST((0)::numeric, EXTRACT(epoch FROM (COALESCE(rangos.t1, rangos.t0) - rangos.t0)))))::double precision AS dwell_sec_roi
   FROM rangos
  WHERE (rangos.roi IS NOT NULL)
  GROUP BY rangos.raw_id, rangos.tienda_ref, rangos.roi;


--
-- Name: v_zone_performance; Type: VIEW; Schema: retail; Owner: -
--

CREATE VIEW retail.v_zone_performance AS
 SELECT z.tienda_ref,
    z.roi AS zone,
    (count(*))::integer AS visits,
    COALESCE(avg(z.dwell_sec_roi), (0)::double precision) AS avg_dwell_sec
   FROM retail.v_zone_dwell z
  GROUP BY z.tienda_ref, z.roi;


--
-- Name: association association_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.association ALTER COLUMN association_id SET DEFAULT nextval('public.association_association_id_seq'::regclass);


--
-- Name: incident incident_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.incident ALTER COLUMN incident_id SET DEFAULT nextval('public.incident_incident_id_seq'::regclass);


--
-- Name: station station_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.station ALTER COLUMN station_id SET DEFAULT nextval('public.station_station_id_seq'::regclass);


--
-- Name: visit_session session_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.visit_session ALTER COLUMN session_id SET DEFAULT nextval('public.visit_session_session_id_seq'::regclass);


--
-- Name: zone zone_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone ALTER COLUMN zone_id SET DEFAULT nextval('public.zone_zone_id_seq'::regclass);


--
-- Name: zone_visit zone_visit_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone_visit ALTER COLUMN zone_visit_id SET DEFAULT nextval('public.zone_visit_zone_visit_id_seq'::regclass);


--
-- Name: raw_event id; Type: DEFAULT; Schema: retail; Owner: -
--

ALTER TABLE ONLY retail.raw_event ALTER COLUMN id SET DEFAULT nextval('retail.raw_event_id_seq'::regclass);


--
-- Name: association association_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.association
    ADD CONSTRAINT association_pkey PRIMARY KEY (association_id);


--
-- Name: incident incident_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.incident
    ADD CONSTRAINT incident_pkey PRIMARY KEY (incident_id);


--
-- Name: station station_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.station
    ADD CONSTRAINT station_pkey PRIMARY KEY (station_id);


--
-- Name: visit_session visit_session_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.visit_session
    ADD CONSTRAINT visit_session_pkey PRIMARY KEY (session_id);


--
-- Name: visit_session visit_session_track_key_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.visit_session
    ADD CONSTRAINT visit_session_track_key_key UNIQUE (track_key);


--
-- Name: zone zone_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone
    ADD CONSTRAINT zone_pkey PRIMARY KEY (zone_id);


--
-- Name: zone zone_station_id_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone
    ADD CONSTRAINT zone_station_id_name_key UNIQUE (station_id, name);


--
-- Name: zone_visit zone_visit_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone_visit
    ADD CONSTRAINT zone_visit_pkey PRIMARY KEY (zone_visit_id);


--
-- Name: zone_visit zone_visit_session_id_zone_id_ts_enter_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone_visit
    ADD CONSTRAINT zone_visit_session_id_zone_id_ts_enter_key UNIQUE (session_id, zone_id, ts_enter);


--
-- Name: raw_event raw_event_pkey; Type: CONSTRAINT; Schema: retail; Owner: -
--

ALTER TABLE ONLY retail.raw_event
    ADD CONSTRAINT raw_event_pkey PRIMARY KEY (id);


--
-- Name: idx_assoc_events; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_assoc_events ON public.association USING btree (a_event_id, b_event_id);


--
-- Name: idx_incident_rule; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_rule ON public.incident USING btree (rule);


--
-- Name: idx_incident_sku_ts; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_sku_ts ON public.incident USING btree (sku, ts);


--
-- Name: idx_incident_station; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_station ON public.incident USING btree (station_id);


--
-- Name: idx_incident_station_ts; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_station_ts ON public.incident USING btree (station_id, ts);


--
-- Name: idx_incident_subject_ts; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_subject_ts ON public.incident USING btree (subject, ts);


--
-- Name: idx_incident_ts; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_ts ON public.incident USING btree (ts);


--
-- Name: idx_incident_type_ts; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_incident_type_ts ON public.incident USING btree (type, ts);


--
-- Name: idx_vs_enter; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_vs_enter ON public.visit_session USING btree (ts_enter);


--
-- Name: idx_vs_exit; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_vs_exit ON public.visit_session USING btree (ts_exit);


--
-- Name: idx_vs_open_sessions; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_vs_open_sessions ON public.visit_session USING btree (track_key) WHERE (ts_exit IS NULL);


--
-- Name: idx_vs_reid; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_vs_reid ON public.visit_session USING btree (reid);


--
-- Name: idx_vs_station_enter; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_vs_station_enter ON public.visit_session USING btree (station_id, ts_enter);


--
-- Name: idx_zone_station; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_zone_station ON public.zone USING btree (station_id);


--
-- Name: idx_zv_enter; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_zv_enter ON public.zone_visit USING btree (ts_enter);


--
-- Name: idx_zv_open; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_zv_open ON public.zone_visit USING btree (session_id, zone_id) WHERE (ts_exit IS NULL);


--
-- Name: idx_zv_session; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_zv_session ON public.zone_visit USING btree (session_id);


--
-- Name: idx_zv_zone; Type: INDEX; Schema: public; Owner: -
--

CREATE INDEX idx_zv_zone ON public.zone_visit USING btree (zone_id);


--
-- Name: idx_raw_event_cliente_id; Type: INDEX; Schema: retail; Owner: -
--

CREATE INDEX idx_raw_event_cliente_id ON retail.raw_event USING btree (cliente_id);


--
-- Name: idx_raw_event_payload_gin; Type: INDEX; Schema: retail; Owner: -
--

CREATE INDEX idx_raw_event_payload_gin ON retail.raw_event USING gin (payload jsonb_path_ops);


--
-- Name: idx_raw_event_received_at; Type: INDEX; Schema: retail; Owner: -
--

CREATE INDEX idx_raw_event_received_at ON retail.raw_event USING btree (received_at);


--
-- Name: idx_raw_event_tienda_ref; Type: INDEX; Schema: retail; Owner: -
--

CREATE INDEX idx_raw_event_tienda_ref ON retail.raw_event USING btree (tienda_ref);


--
-- Name: ux_raw_event_dupe; Type: INDEX; Schema: retail; Owner: -
--

CREATE UNIQUE INDEX ux_raw_event_dupe ON retail.raw_event USING btree (tienda_ref, cliente_id, payload_hash);


--
-- Name: visit_session set_visit_session_duration; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER set_visit_session_duration BEFORE INSERT OR UPDATE OF ts_exit ON public.visit_session FOR EACH ROW EXECUTE FUNCTION public.trg_set_visit_session_duration();


--
-- Name: zone_visit set_zone_visit_dwell; Type: TRIGGER; Schema: public; Owner: -
--

CREATE TRIGGER set_zone_visit_dwell BEFORE INSERT OR UPDATE OF ts_exit ON public.zone_visit FOR EACH ROW EXECUTE FUNCTION public.trg_set_zone_visit_dwell();


--
-- Name: association association_a_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.association
    ADD CONSTRAINT association_a_event_id_fkey FOREIGN KEY (a_event_id) REFERENCES public.incident(incident_id) ON DELETE CASCADE;


--
-- Name: association association_b_event_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.association
    ADD CONSTRAINT association_b_event_id_fkey FOREIGN KEY (b_event_id) REFERENCES public.incident(incident_id) ON DELETE CASCADE;


--
-- Name: incident incident_station_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.incident
    ADD CONSTRAINT incident_station_id_fkey FOREIGN KEY (station_id) REFERENCES public.station(station_id);


--
-- Name: visit_session visit_session_station_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.visit_session
    ADD CONSTRAINT visit_session_station_id_fkey FOREIGN KEY (station_id) REFERENCES public.station(station_id) ON DELETE CASCADE;


--
-- Name: zone zone_station_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone
    ADD CONSTRAINT zone_station_id_fkey FOREIGN KEY (station_id) REFERENCES public.station(station_id) ON DELETE CASCADE;


--
-- Name: zone_visit zone_visit_session_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone_visit
    ADD CONSTRAINT zone_visit_session_id_fkey FOREIGN KEY (session_id) REFERENCES public.visit_session(session_id) ON DELETE CASCADE;


--
-- Name: zone_visit zone_visit_zone_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.zone_visit
    ADD CONSTRAINT zone_visit_zone_id_fkey FOREIGN KEY (zone_id) REFERENCES public.zone(zone_id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--

\unrestrict cFh9CfGEKdEj820oys6vfya7rKliQfTEvbphpqbe34r6T1yaJWDs9P7pZzyIj05

