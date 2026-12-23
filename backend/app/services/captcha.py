import base64
import secrets
import string
from captcha.image import ImageCaptcha

CAPTCHA_ALPHABET = ''.join(c for c in string.ascii_uppercase + string.digits if c not in '0O1I')

async def create(redis, client_id):
    cid = secrets.token_urlsafe(32)
    answer = ''.join(secrets.choice(CAPTCHA_ALPHABET) for _ in range(4))
    image = ImageCaptcha(width=140, height=48).generate(answer).read()
    await redis.set(f'captcha:{client_id}', f'{cid}:{answer}', ex=120)
    return cid, 'data:image/png;base64,' + base64.b64encode(image).decode()

async def consume(redis, client_id, cid, answer):
    value = await redis.eval('''
    local value = redis.call('GET', KEYS[1])
    if not value then return false end
    if string.sub(value,1,string.len(ARGV[1])+1) ~= ARGV[1] .. ':' then return false end
    redis.call('DEL',KEYS[1])
    return string.sub(value,string.len(ARGV[1])+2)
    ''', 1, f'captcha:{client_id}', cid)
    if not value:
        return 'expired'
    return 'ok' if secrets.compare_digest(value.decode(), answer) else 'invalid'
