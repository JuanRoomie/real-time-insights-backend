# backend/services/backend/core/config.py
import os
from dotenv import load_dotenv
load_dotenv()

API_TOKEN = os.getenv("API_TOKEN", "changeme")

# Lista de orígenes permitidos (separados por coma en .env) o defaults útiles en LAN/Docker
_default_origins = [
    "http://localhost:5173",
    "http://localhost:8080",
    "http://192.168.1.72:8080",
    "http://172.18.0.1:8080",   # <- el que ves en el error del navegador
]
_env_origins = os.getenv("CORS_ORIGINS")
if _env_origins:
    CORS_ORIGINS = [o.strip() for o in _env_origins.split(",") if o.strip()]
else:
    CORS_ORIGINS = _default_origins

DATABASE_URL = os.getenv("DATABASE_URL")