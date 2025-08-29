from fastapi import APIRouter, HTTPException, Depends, Header
from typing import Optional
from app.services.clerk_auth import verify_clerk_token, get_user_info

router = APIRouter()

@router.post("/verify")
async def verify_token(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="No authorization header")
    
    token = authorization.replace("Bearer ", "")
    try:
        user_id = await verify_clerk_token(token)
        user_info = await get_user_info(user_id)
        return {
            "valid": True,
            "user_id": user_id,
            "user": user_info
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@router.get("/me")
async def get_current_user(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(status_code=401, detail="No authorization header")
    
    token = authorization.replace("Bearer ", "")
    try:
        user_id = await verify_clerk_token(token)
        user_info = await get_user_info(user_id)
        return user_info
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))