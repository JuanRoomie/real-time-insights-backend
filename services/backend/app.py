from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from core.config import CORS_ORIGINS
from domains.events.router import router as events_router
from domains.loss_prevention.router import router as lp_router
from domains.retail.router import router as retail_router
from domains.selfcheckout.router import router as sc_router


app = FastAPI(title="Roomie Vision Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

@app.get("/health")
def health(): return {"ok": True}

# --- WS muy simple para probar ---
@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    # Si quieres validar origin manualmente:
    # origin = ws.headers.get("origin")
    # if origin not in CORS_ORIGINS: await ws.close(code=1008); return

    await ws.accept()
    try:
        await ws.send_text('{"kind":"hello","data":"ws-ok"}')
        while True:
            _ = await ws.receive_text()  # lee lo que envíe el cliente
            # opcional: responder ping/pong, etc.
    except WebSocketDisconnect:
        pass

app.include_router(events_router)
app.include_router(lp_router)
app.include_router(retail_router)
app.include_router(sc_router)

