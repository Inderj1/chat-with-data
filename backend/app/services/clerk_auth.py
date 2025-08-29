import httpx
from app.core.config import settings
from typing import Dict, Optional
import jwt
from jwt import PyJWKClient

class ClerkAuth:
    def __init__(self):
        self.secret_key = settings.CLERK_SECRET_KEY
        self.publishable_key = settings.CLERK_PUBLISHABLE_KEY
        self.jwks_url = f"https://{self.publishable_key.split('_')[1]}.clerk.accounts.dev/.well-known/jwks.json"
        self.jwks_client = PyJWKClient(self.jwks_url) if self.publishable_key else None
    
    async def verify_token(self, token: str) -> str:
        if not self.jwks_client:
            raise ValueError("Clerk not configured")
        
        try:
            signing_key = self.jwks_client.get_signing_key_from_jwt(token)
            data = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                options={"verify_exp": True}
            )
            return data.get("sub")
        except Exception as e:
            raise ValueError(f"Invalid token: {str(e)}")
    
    async def get_user_info(self, user_id: str) -> Dict:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.clerk.dev/v1/users/{user_id}",
                headers={
                    "Authorization": f"Bearer {self.secret_key}",
                    "Content-Type": "application/json"
                }
            )
            if response.status_code == 200:
                return response.json()
            else:
                raise ValueError("Failed to get user info")

clerk_auth = ClerkAuth()

async def verify_clerk_token(token: str) -> str:
    return await clerk_auth.verify_token(token)

async def get_user_info(user_id: str) -> Dict:
    return await clerk_auth.get_user_info(user_id)