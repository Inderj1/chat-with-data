from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional, List, Dict
from pydantic import BaseModel
import uuid
from datetime import datetime

from app.core.redis_client import redis_client
from app.services.clerk_auth import verify_clerk_token
from app.services.nlp_sql import NLPtoSQL
from app.services.chat_service import ChatService

router = APIRouter()

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    context: Optional[Dict] = None

class ChatResponse(BaseModel):
    conversation_id: str
    message: str
    sql: Optional[str] = None
    data: Optional[List[Dict]] = None
    metadata: Optional[Dict] = None

chat_service = ChatService()
nlp_sql_service = NLPtoSQL()

@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    authorization: Optional[str] = Header(None)
):
    user_id = None
    if authorization:
        token = authorization.replace("Bearer ", "")
        try:
            user_id = await verify_clerk_token(token)
        except:
            pass
    
    conversation_id = request.conversation_id or str(uuid.uuid4())
    
    if user_id:
        await redis_client.add_user_conversation(user_id, conversation_id)
    
    await redis_client.add_message(
        conversation_id=conversation_id,
        user_id=user_id or "anonymous",
        message={"role": "user", "content": request.message}
    )
    
    try:
        response = await chat_service.process_message(
            message=request.message,
            conversation_id=conversation_id,
            context=request.context
        )
        
        await redis_client.add_message(
            conversation_id=conversation_id,
            user_id="assistant",
            message={"role": "assistant", "content": response["message"]}
        )
        
        return ChatResponse(
            conversation_id=conversation_id,
            message=response["message"],
            sql=response.get("sql"),
            data=response.get("data"),
            metadata=response.get("metadata")
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/conversations")
async def get_user_conversations(authorization: Optional[str] = Header(None)):
    # Make authentication optional for now
    if not authorization:
        # Return empty list for unauthenticated users
        return []
    
    token = authorization.replace("Bearer ", "")
    try:
        user_id = await verify_clerk_token(token)
        conversations = await redis_client.get_user_conversations(user_id)
        
        conversation_details = []
        for conv_id in conversations:
            messages = await redis_client.get_messages(conv_id, limit=1)
            if messages:
                conversation_details.append({
                    "id": conv_id,
                    "last_message": messages[-1]["content"],
                    "timestamp": messages[-1]["timestamp"]
                })
        
        return conversation_details
    except Exception as e:
        # Return empty list instead of raising 401 for better UX
        return []

@router.get("/conversation/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    limit: int = 100,
    authorization: Optional[str] = Header(None)
):
    messages = await redis_client.get_messages(conversation_id, limit=limit)
    return {"conversation_id": conversation_id, "messages": messages}