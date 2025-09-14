from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from backend.websocket_manager import manager, create_jump_link, JWT_SECRET
import jwt
import asyncio
import redis.asyncio as redis
import os
from dotenv import load_dotenv

load_dotenv()

UPSTASH_REDIS_PASSWORD = os.getenv("UPSTASH_REDIS_PASSWORD")
UPSTASH_REDIS_HOST = os.getenv("UPSTASH_REDIS_HOST")
UPSTASH_REDIS_PORT = os.getenv("UPSTASH_REDIS_PORT")
JWT_SECRET = os.getenv("JWT_SECRET")

r = redis.Redis(
    host=UPSTASH_REDIS_HOST,
    port=int(UPSTASH_REDIS_PORT),
    password=UPSTASH_REDIS_PASSWORD,
    ssl=True,
    ssl_cert_reqs=None,
    decode_responses=True
)

app = FastAPI()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            await manager.broadcast(f"Client says: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)

@app.get("/update/{msg}")
async def send_update(msg: str):
    # Simulate saving to Redis
    await r.set("latest_msg", msg)
    # Broadcast to connected clients
    await manager.broadcast(msg)
    return {"status": "sent", "msg": msg}

@app.get("/jump/{token}")
async def jump_to_session(token: str):
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        session_id = payload["session_id"]
        return {"status": "ok", "session_id": session_id}
    except jwt.ExpiredSignatureError:
        return {"status": "error", "message": "Link expired"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.get("/generate_link/{session_id}")
def generate_link(session_id: str):
    link = create_jump_link(session_id)
    return {"link": link}
