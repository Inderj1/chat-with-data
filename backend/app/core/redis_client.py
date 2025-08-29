import redis.asyncio as redis
from typing import Optional, Dict, List, Any
import json
from datetime import datetime, timedelta
from app.core.config import settings

class RedisClient:
    def __init__(self):
        self.redis: Optional[redis.Redis] = None
        
    async def initialize(self):
        self.redis = await redis.from_url(
            f"redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}",
            password=settings.REDIS_PASSWORD if settings.REDIS_PASSWORD else None,
            decode_responses=True
        )
    
    async def close(self):
        if self.redis:
            await self.redis.close()
    
    async def ping(self) -> bool:
        try:
            await self.redis.ping()
            return True
        except:
            return False
    
    async def get_conversation(self, conversation_id: str) -> Optional[Dict]:
        key = f"conversation:{conversation_id}"
        data = await self.redis.get(key)
        return json.loads(data) if data else None
    
    async def save_conversation(self, conversation_id: str, data: Dict, ttl: int = 86400):
        key = f"conversation:{conversation_id}"
        await self.redis.setex(key, ttl, json.dumps(data))
    
    async def add_message(self, conversation_id: str, user_id: str, message: Dict):
        messages_key = f"messages:{conversation_id}"
        message_data = {
            **message,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        }
        await self.redis.rpush(messages_key, json.dumps(message_data))
        await self.redis.expire(messages_key, 86400)
    
    async def get_messages(self, conversation_id: str, limit: int = 100) -> List[Dict]:
        messages_key = f"messages:{conversation_id}"
        messages = await self.redis.lrange(messages_key, -limit, -1)
        return [json.loads(msg) for msg in messages]
    
    async def get_user_conversations(self, user_id: str) -> List[str]:
        pattern = f"user:{user_id}:conversations"
        conversations = await self.redis.smembers(pattern)
        return list(conversations) if conversations else []
    
    async def add_user_conversation(self, user_id: str, conversation_id: str):
        key = f"user:{user_id}:conversations"
        await self.redis.sadd(key, conversation_id)
        await self.redis.expire(key, 604800)  # 7 days
    
    async def cache_sql(self, query_hash: str, sql: str, ttl: int = 3600):
        key = f"sql_cache:{query_hash}"
        await self.redis.setex(key, ttl, sql)
    
    async def get_cached_sql(self, query_hash: str) -> Optional[str]:
        key = f"sql_cache:{query_hash}"
        return await self.redis.get(key)
    
    async def cache_embedding(self, text_hash: str, embedding: List[float], ttl: int = 2592000):
        key = f"embedding:{text_hash}"
        await self.redis.setex(key, ttl, json.dumps(embedding))
    
    async def get_cached_embedding(self, text_hash: str) -> Optional[List[float]]:
        key = f"embedding:{text_hash}"
        data = await self.redis.get(key)
        return json.loads(data) if data else None

redis_client = RedisClient()