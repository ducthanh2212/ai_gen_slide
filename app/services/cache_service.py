"""
Cache service for storing PPTX bytes in Redis with TTL support.
Falls back to in-memory storage if Redis is not configured.
"""
import os
import time
import base64
import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

try:
    import aioredis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logging.warning("aioredis not available, using in-memory cache fallback")

logger = logging.getLogger(__name__)

class CacheService:
    """Cache service with Redis and in-memory fallback."""
    
    def __init__(self):
        self.redis_client = None
        self.memory_cache: Dict[str, Dict[str, Any]] = {}
        self.redis_url = os.getenv('REDIS_URL', '').strip()
        
    async def initialize(self):
        """Initialize Redis connection if available and configured."""
        if REDIS_AVAILABLE and self.redis_url:
            try:
                self.redis_client = aioredis.from_url(
                    self.redis_url,
                    decode_responses=False,  # Keep binary data as bytes
                    retry_on_timeout=True,
                    socket_timeout=5.0,
                    socket_connect_timeout=5.0
                )
                # Test connection
                await self.redis_client.ping()
                logger.info("✅ Redis connection established successfully")
                return True
            except Exception as e:
                logger.warning(f"❌ Redis connection failed: {e}")
                logger.info("🔄 Falling back to in-memory cache")
                self.redis_client = None
                return False
        else:
            if not REDIS_AVAILABLE:
                logger.info("📦 aioredis not installed, using in-memory cache")
            elif not self.redis_url:
                logger.info("🔧 REDIS_URL not configured, using in-memory cache")
            else:
                logger.info("💾 Using in-memory cache")
            return False
    
    async def cache_pptx_bytes(self, presentation_id: str, pptx_bytes: bytes, ttl: int = 900) -> bool:
        """
        Cache PPTX bytes with TTL.
        
        Args:
            presentation_id: Unique identifier for the presentation
            pptx_bytes: PPTX file bytes
            ttl: Time to live in seconds (default 15 minutes)
            
        Returns:
            bool: True if cached successfully
        """
        try:
            if self.redis_client:
                # Use Redis
                encoded_bytes = base64.b64encode(pptx_bytes).decode('utf-8')
                await self.redis_client.setex(
                    f"pptx:{presentation_id}",
                    ttl,
                    encoded_bytes
                )
                logger.info(f"✅ Cached PPTX bytes for {presentation_id} in Redis (TTL: {ttl}s)")
                return True
            else:
                # Use in-memory cache
                expire_time = time.time() + ttl
                self.memory_cache[presentation_id] = {
                    'bytes': pptx_bytes,
                    'expire_time': expire_time
                }
                logger.info(f"✅ Cached PPTX bytes for {presentation_id} in memory (TTL: {ttl}s)")
                return True
                
        except Exception as e:
            logger.error(f"❌ Failed to cache PPTX bytes for {presentation_id}: {e}")
            return False
    
    async def get_pptx_bytes(self, presentation_id: str) -> Optional[bytes]:
        """
        Retrieve PPTX bytes from cache.
        
        Args:
            presentation_id: Unique identifier for the presentation
            
        Returns:
            bytes or None: PPTX bytes if found and not expired
        """
        try:
            if self.redis_client:
                # Get from Redis
                encoded_bytes = await self.redis_client.get(f"pptx:{presentation_id}")
                if encoded_bytes:
                    pptx_bytes = base64.b64decode(encoded_bytes.decode('utf-8'))
                    logger.info(f"✅ Retrieved PPTX bytes for {presentation_id} from Redis")
                    return pptx_bytes
                else:
                    logger.info(f"❌ PPTX bytes for {presentation_id} not found or expired in Redis")
                    return None
            else:
                # Get from in-memory cache
                if presentation_id in self.memory_cache:
                    cache_item = self.memory_cache[presentation_id]
                    if time.time() <= cache_item['expire_time']:
                        logger.info(f"✅ Retrieved PPTX bytes for {presentation_id} from memory")
                        return cache_item['bytes']
                    else:
                        # Expired, remove from cache
                        del self.memory_cache[presentation_id]
                        logger.info(f"❌ PPTX bytes for {presentation_id} expired in memory cache")
                        return None
                else:
                    logger.info(f"❌ PPTX bytes for {presentation_id} not found in memory cache")
                    return None
                    
        except Exception as e:
            logger.error(f"❌ Failed to retrieve PPTX bytes for {presentation_id}: {e}")
            return None
    
    async def refresh_ttl(self, presentation_id: str, ttl: int = 900) -> bool:
        """
        Refresh TTL for cached PPTX bytes.
        
        Args:
            presentation_id: Unique identifier for the presentation
            ttl: New time to live in seconds (default 15 minutes)
            
        Returns:
            bool: True if TTL refreshed successfully
        """
        try:
            if self.redis_client:
                # Refresh TTL in Redis
                result = await self.redis_client.expire(f"pptx:{presentation_id}", ttl)
                if result:
                    logger.info(f"✅ Refreshed TTL for {presentation_id} in Redis (TTL: {ttl}s)")
                    return True
                else:
                    logger.info(f"❌ Key {presentation_id} not found in Redis for TTL refresh")
                    return False
            else:
                # Refresh TTL in memory cache
                if presentation_id in self.memory_cache:
                    self.memory_cache[presentation_id]['expire_time'] = time.time() + ttl
                    logger.info(f"✅ Refreshed TTL for {presentation_id} in memory (TTL: {ttl}s)")
                    return True
                else:
                    logger.info(f"❌ Key {presentation_id} not found in memory cache for TTL refresh")
                    return False
                    
        except Exception as e:
            logger.error(f"❌ Failed to refresh TTL for {presentation_id}: {e}")
            return False
    
    async def key_exists(self, presentation_id: str) -> bool:
        """
        Check if a key exists in cache.
        
        Args:
            presentation_id: Unique identifier for the presentation
            
        Returns:
            bool: True if key exists and not expired
        """
        try:
            if self.redis_client:
                result = await self.redis_client.exists(f"pptx:{presentation_id}")
                return bool(result)
            else:
                if presentation_id in self.memory_cache:
                    return time.time() <= self.memory_cache[presentation_id]['expire_time']
                return False
        except Exception as e:
            logger.error(f"❌ Failed to check key existence for {presentation_id}: {e}")
            return False
    
    async def cleanup_expired_keys(self):
        """Clean up expired keys from memory cache (Redis handles this automatically)."""
        if not self.redis_client:  # Only needed for memory cache
            try:
                current_time = time.time()
                expired_keys = [
                    key for key, value in self.memory_cache.items()
                    if current_time > value['expire_time']
                ]
                for key in expired_keys:
                    del self.memory_cache[key]
                if expired_keys:
                    logger.info(f"🧹 Cleaned up {len(expired_keys)} expired keys from memory cache")
            except Exception as e:
                logger.error(f"❌ Failed to cleanup expired keys: {e}")
    
    async def close(self):
        """Close Redis connection if exists."""
        if self.redis_client:
            try:
                await self.redis_client.close()
                logger.info("✅ Redis connection closed")
            except Exception as e:
                logger.error(f"❌ Error closing Redis connection: {e}")

# Global cache service instance
cache_service = CacheService()

async def get_cache_service() -> CacheService:
    """Get the global cache service instance."""
    return cache_service
