"""
Redis缓存模块
处理短期记忆和高频请求缓存
"""
from typing import Any, Dict, List, Optional
import json
import redis.asyncio as redis

from agent_framework.config.settings import settings
from agent_framework.config.logging_config import get_logger

logger = get_logger(__name__)


class RedisCache:
    """Redis缓存管理器"""
    
    _instance: Optional["RedisCache"] = None
    _client: Optional[redis.Redis] = None
    
    def __new__(cls) -> "RedisCache":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    async def initialize(self) -> None:
        """初始化Redis连接"""
        if self._client is None:
            self._client = redis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True
            )
            logger.info("Redis连接已初始化")
    
    async def close(self) -> None:
        """关闭Redis连接"""
        if self._client:
            await self._client.close()
            self._client = None
            logger.info("Redis连接已关闭")
    
    async def get(self, key: str) -> Optional[Any]:
        """获取缓存值"""
        if self._client is None:
            await self.initialize()
        
        value = await self._client.get(key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return None
    
    async def set(self, key: str, value: Any, expire: Optional[int] = None) -> bool:
        """设置缓存值"""
        if self._client is None:
            await self.initialize()
        
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        
        return await self._client.set(key, value, ex=expire)
    
    async def delete(self, key: str) -> bool:
        """删除缓存"""
        if self._client is None:
            await self.initialize()
        return bool(await self._client.delete(key))
    
    async def exists(self, key: str) -> bool:
        """检查键是否存在"""
        if self._client is None:
            await self.initialize()
        return bool(await self._client.exists(key))
    
    # Hash操作
    async def hset(self, name: str, key: str, value: Any, expire: Optional[int] = None) -> int:
        """设置Hash字段"""
        if self._client is None:
            await self.initialize()
        
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        
        result = await self._client.hset(name, key, value)
        if expire:
            await self._client.expire(name, expire)
        return result
    
    async def hget(self, name: str, key: str) -> Optional[Any]:
        """获取Hash字段"""
        if self._client is None:
            await self.initialize()
        
        value = await self._client.hget(name, key)
        if value:
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        return None
    
    async def hgetall(self, name: str) -> Dict[str, Any]:
        """获取所有Hash字段"""
        if self._client is None:
            await self.initialize()
        
        data = await self._client.hgetall(name)
        result = {}
        for k, v in data.items():
            try:
                result[k] = json.loads(v)
            except json.JSONDecodeError:
                result[k] = v
        return result
    
    # List操作
    async def lpush(self, name: str, *values: Any, maxlen: Optional[int] = None) -> int:
        """左侧推入列表"""
        if self._client is None:
            await self.initialize()
        
        serialized = [
            json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v
            for v in values
        ]
        result = await self._client.lpush(name, *serialized)
        if maxlen:
            await self._client.ltrim(name, 0, maxlen - 1)
        return result
    
    async def lrange(self, name: str, start: int = 0, end: int = -1) -> List[Any]:
        """获取列表范围"""
        if self._client is None:
            await self.initialize()
        
        data = await self._client.lrange(name, start, end)
        result = []
        for item in data:
            try:
                result.append(json.loads(item))
            except json.JSONDecodeError:
                result.append(item)
        return result
    
    async def test_connection(self) -> bool:
        """测试连接"""
        try:
            if self._client is None:
                await self.initialize()
            await self._client.ping()
            logger.info("Redis连接测试成功")
            return True
        except Exception as e:
            logger.error(f"Redis连接测试失败: {e}")
            return False


# 全局Redis缓存实例
redis_cache = RedisCache()


# 会话存储
class SessionStore:
    """会话存储管理"""
    
    PREFIX = "session:"
    MESSAGE_HISTORY_KEY = "messages"
    CONTEXT_KEY = "context"
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.key = f"{self.PREFIX}{session_id}"

    @property
    def default_expire(self) -> int:
        return settings.session_ttl_seconds
    
    async def add_message(self, role: str, content: str, expire: Optional[int] = None) -> None:
        """添加消息"""
        message = {"role": role, "content": content}
        await redis_cache.lpush(
            f"{self.key}:{self.MESSAGE_HISTORY_KEY}",
            message,
            maxlen=100
        )
        await redis_cache.expire(
            f"{self.key}:{self.MESSAGE_HISTORY_KEY}",
            expire or self.default_expire
        )
    
    async def get_messages(self, limit: int = 20) -> List[Dict]:
        """获取消息历史"""
        return await redis_cache.lrange(
            f"{self.key}:{self.MESSAGE_HISTORY_KEY}",
            start=-limit
        )
    
    async def set_context(self, context: Dict, expire: Optional[int] = None) -> None:
        """设置上下文"""
        await redis_cache.set(
            f"{self.key}:{self.CONTEXT_KEY}",
            context,
            expire=expire or self.default_expire
        )
    
    async def get_context(self) -> Optional[Dict]:
        """获取上下文"""
        return await redis_cache.get(f"{self.key}:{self.CONTEXT_KEY}")
    
    async def clear(self) -> None:
        """清除会话"""
        await redis_cache.delete(f"{self.key}:{self.MESSAGE_HISTORY_KEY}")
        await redis_cache.delete(f"{self.key}:{self.CONTEXT_KEY}")

