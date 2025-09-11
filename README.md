# 📖 Roomie Vision Backend – Collector + BD

Este backend recibe **eventos de los pipelines de visión** (ej. “posible robo”), los guarda en una **base de datos Postgres** y expone **endpoints de analíticas** para que el frontend muestre KPIs.

---

## 🚀 Estructura del proyecto

roomie-vision/
├─ services/
│  └─ backend/              # Backend FastAPI (monolito modular)
│     ├─ app.py             # Punto de entrada, ensambla la app y routers
│     ├─ core/              # Código compartido (infra)
│     │  ├─ config.py       # Carga variables de entorno (.env)
│     │  └─ db.py           # Conexión a Postgres (SQLAlchemy)
│     ├─ domains/           # Módulos por dominio de negocio
│     │  ├─ events/         # Collector de eventos desde pipelines
│     │  │  ├─ router.py    # Endpoint POST /events/theft
│     │  │  ├─ schemas.py   # Modelos Pydantic (TheftEvent, BBox)
│     │  │  └─ repo.py      # Inserción de eventos en BD
│     │  └─ loss_prevention/  # Analíticas específicas de Loss Prevention
│     │     ├─ router.py    # Endpoint GET /lp/analytics/overview
│     │     └─ service.py   # Consultas agregadas (incidents, savings, peaks…)
│     └─ requirements.txt   # Dependencias del backend
├─ database/
│  └─ schema.sql            # Definición de tablas (station, incident, índices)
├─ deploy/
│  └─ docker-compose.yml    # Levanta Postgres en contenedor
└─ .env                     # Configuración de entorno (API_TOKEN, DB, CORS)

---

## 📂 Función de cada carpeta

- **services/backend**  
  Aquí vive la aplicación FastAPI. Es modular: cada dominio (ej. events, loss_prevention) tiene su propio router, modelos y lógica.

- **core**  
  Utilidades comunes.  
  - config.py: lee variables de entorno desde .env.  
  - db.py: crea la conexión y sesión con la base de datos.

- **domains/events**  
  Módulo de ingesta.  
  - router.py: define el endpoint /events/theft.  
  - schemas.py: valida el JSON que envían los pipelines (TheftEvent, BBox).  
  - repo.py: inserta los eventos en la tabla incident.

- **domains/loss_prevention**  
  Módulo de analíticas de Loss Prevention.  
  - router.py: define el endpoint /lp/analytics/overview.  
  - service.py: ejecuta queries a la BD para obtener métricas (incidentes, horas pico, artículos comunes, etc.).

- **database**  
  - schema.sql: define las tablas station e incident, e índices para acelerar consultas.

- **deploy**  
  - docker-compose.yml: arranca un contenedor de Postgres local para desarrollo.

---

## 🔑 Variables de entorno (.env)

Ejemplo:
API_TOKEN=changeme
CORS_ORIGINS=http://localhost:5173
DATABASE_URL=postgresql+psycopg2://roomie:roomie@localhost:5432/lossprev

- API_TOKEN: clave simple para autenticar requests desde los pipelines.  
- CORS_ORIGINS: dominios permitidos para consumir la API desde el frontend.  
- DATABASE_URL: cadena de conexión a Postgres.

---

## 🧪 Endpoints principales

- **Collector (desde pipeline)**  
  POST /events/theft  
  Guarda eventos de “posible robo” en la BD.

- **Analytics (para frontend)**  
  GET /lp/analytics/overview?from_ts=...&to_ts=...  
  Devuelve métricas para las tarjetas del dashboard:
  - Total de incidentes
  - Estimated savings
  - Station performance
  - Peak times
  - Common items
  - Weekly summary

- **Health check**  
  GET /health → { "ok": true }

---

## ▶️ Cómo correrlo

1. **Levanta la base de datos**  
   cd deploy  
   docker compose up -d

2. **Carga el esquema**  
   psql "postgresql://roomie:roomie@localhost:5432/lossprev" -f database/schema.sql

3. **Arranca el backend**  
   cd services/backend  
   source .venv/bin/activate  
   uvicorn app:app --reload --port 8000

4. **Probar health**  
   curl http://localhost:8000/health

---

## 📌 Notas para modificar o extender

- Si agregas otro caso de uso (ej. Retail o Warehouse), crea una nueva carpeta en domains/ con su propio router.py, service.py y schemas.py.  
- Si un pipeline nuevo manda otro tipo de evento, añade un endpoint en domains/events/router.py y ajusta schemas.py.  
- Cuando escale el proyecto, puedes separar módulos en microservicios manteniendo los mismos contratos (/events/..., /lp/...).
