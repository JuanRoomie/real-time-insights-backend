from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from core.config import CORS_ORIGINS
from domains.events.router import router as events_router
from domains.loss_prevention.router import router as lp_router

app = FastAPI(title="Roomie Vision Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

@app.get("/health")
def health(): return {"ok": True}

app.include_router(events_router)
app.include_router(lp_router)
