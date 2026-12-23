import time
from ..core.errors import ApiException
async def check(redis, operation, ip):
    now = int(time.time())
    remaining = 60 - now % 60
    count = await redis.eval('''
    local count=redis.call('INCR',KEYS[1])
    if count==1 then redis.call('EXPIRE',KEYS[1],ARGV[1]) end
    return count
    ''', 1, f'rate:{operation}:{ip}:{now // 60}', remaining)
    if count > (30 if operation == 'captcha' else 10):
        raise ApiException(429, 'RATE_LIMITED', '请求过于频繁，请稍后重试', {'Retry-After':str(remaining)})
