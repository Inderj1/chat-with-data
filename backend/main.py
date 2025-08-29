from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv
from typing import Dict, List
import json

from app.core.config import settings
from app.core.redis_client import redis_client
from app.api.v1 import chat, auth, data
from app.websocket.manager import ConnectionManager
from app.services.clerk_auth import verify_clerk_token

load_dotenv()

manager = ConnectionManager()

@asynccontextmanager
async def lifespan(app: FastAPI):
    await redis_client.initialize()
    yield
    await redis_client.close()

app = FastAPI(
    title="Claude Chat API",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["chat"])
app.include_router(data.router, prefix="/api/v1/data", tags=["data"])

@app.get("/")
async def root():
    return {"message": "Claude Chat API", "status": "online"}

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "redis": await redis_client.ping(),
        "version": "1.0.0"
    }

@app.websocket("/ws/{conversation_id}")
async def websocket_endpoint(
    websocket: WebSocket, 
    conversation_id: str,
    token: str = None
):
    user_id = None
    if token:
        try:
            user_id = await verify_clerk_token(token)
        except:
            await websocket.close(code=1008)
            return
    
    await manager.connect(websocket, conversation_id, user_id)
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            await redis_client.add_message(
                conversation_id=conversation_id,
                user_id=user_id,
                message=message
            )
            
            await manager.send_to_conversation(conversation_id, message, websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, conversation_id)
        await manager.broadcast_to_conversation(
            conversation_id,
            {"type": "user_disconnected", "user_id": user_id}
        )