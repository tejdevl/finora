"""Atomic per-scope rolling windows using the Redis server clock."""
from functools import lru_cache
from secrets import token_hex

from django.conf import settings
from django.utils.crypto import salted_hmac
from redis import Redis
from redis.backoff import NoBackoff
from redis.retry import Retry
from redis.exceptions import RedisError
from rest_framework.throttling import SimpleRateThrottle, UserRateThrottle as UserBase

WINDOW = """
local t = redis.call('TIME')
local now = tonumber(t[1])*1000 + math.floor(tonumber(t[2])/1000)
local ttl = tonumber(ARGV[1])
redis.call('ZREMRANGEBYSCORE',KEYS[1],'-inf',now-ttl)
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then
    return ttl - now + tonumber(redis.call('ZRANGE',KEYS[1],0,0,'WITHSCORES')[2])
end
redis.call('ZADD',KEYS[1],now,ARGV[3])
redis.call('PEXPIRE',KEYS[1],ttl)
return 0
"""


@lru_cache
def client():
    return Redis(host="redis", password=settings.REDIS_PASSWORD, socket_timeout=2,
                 socket_connect_timeout=2, retry=Retry(NoBackoff(), 0))


def consume(key, count, seconds):
    key = salted_hmac("finora.limit", key, algorithm="sha256").hexdigest()
    try:
        return client().eval(WINDOW, 1, key, seconds * 1000, count, token_hex(16)) / 1000
    except RedisError:
        return seconds


class Atomic:
    def allow_request(self, request, view):
        if not settings.PRODUCTION:
            return super().allow_request(request, view)
        self.delay = consume(self.get_cache_key(request, view), self.num_requests, self.duration)
        return not self.delay

    def wait(self):
        return self.delay if settings.PRODUCTION else super().wait()


class AddressBase(Atomic, SimpleRateThrottle):
    pass


class UserRateThrottle(Atomic, UserBase):
    pass


class Standard(UserRateThrottle):
    scope = "workspace"
    rate = "180/min"

    def allow_request(self, request, view):
        return not settings.PRODUCTION or super().allow_request(request, view)

