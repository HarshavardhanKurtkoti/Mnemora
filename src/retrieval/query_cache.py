"""Optional cache for query vectors. Always retrieve passages from the live index."""
from functools import lru_cache
from hashlib import sha256
import json
import math

from redis import Redis, RedisError
from redis.backoff import NoBackoff
from redis.retry import Retry

from src.config.settings import settings


@lru_cache(maxsize=1)
def connection():
    return Redis.from_url(settings.REDIS_URL.get_secret_value(), socket_connect_timeout=0.3,
                          socket_timeout=0.3, retry=Retry(NoBackoff(), 0))


def embedding(model, collection, query):
    if not settings.REDIS_URL or not settings.EMBEDDING_CACHE_SECONDS:
        return model.embed_query(query)
    model_id = getattr(model, "model_name", None) or getattr(model, "model", None)
    if not isinstance(model_id, str):
        return model.embed_query(query)
    identity = json.dumps([collection, type(model).__name__, model_id, query])
    key = "mnemora:embedding:v1:" + sha256(identity.encode()).hexdigest()
    try:
        client = connection()
        cached = client.get(key)
        if cached:
            vector = json.loads(cached)
            if isinstance(vector, list) and vector and all(
                isinstance(x, (int, float)) and math.isfinite(x) for x in vector
            ):
                return vector
    except (RedisError, ValueError, OverflowError):
        return model.embed_query(query)
    vector = model.embed_query(query)
    try:
        client.setex(key, settings.EMBEDDING_CACHE_SECONDS, json.dumps(vector))
    except RedisError:
        pass
    return vector
