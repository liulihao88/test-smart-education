"""Run against a dedicated live backend and Redis; never print challenge answers."""
import asyncio
import os

import httpx
from redis.asyncio import Redis


async def main():
    redis = Redis.from_url(os.environ['REDIS_URL'], decode_responses=True)
    async with httpx.AsyncClient(
        base_url=os.environ.get('CAPTCHA_TEST_URL', 'http://127.0.0.1:58005/api/v1'),
        headers={'Origin': os.environ['PUBLIC_ORIGIN']},
    ) as client:
        async def challenge():
            response = await client.get('/auth/captcha')
            assert response.status_code == 200, response.text
            data = response.json()['data']
            key = 'captcha:' + client.cookies['se_captcha_client']
            stored = await redis.get(key)
            cid, answer = stored.split(':')
            assert cid == data['captcha_id']
            assert len(answer) == 4
            assert set(answer) <= set('ABCDEFGHJKLMNPQRSTUVWXYZ23456789')
            assert data['expires_in'] == 120
            assert 119 <= await redis.ttl(key) <= 120
            assert data['image_data_url'].startswith('data:image/png;base64,')
            return dict(username='teacher_demo', password=os.environ['DEMO_PASSWORD'],
                        captcha_id=cid, captcha_code=answer)

        async def login(body, code):
            response = await client.post('/auth/login', json=body)
            assert response.json()['code'] == code, response.text

        assert (await client.get('/ready')).status_code == 200
        for _ in range(24):
            await challenge()
        print('PASS 24 live captcha samples: alphabet, length, PNG, 120s declaration and Redis TTL')
        old = await challenge()
        current = await challenge()
        await login(old, 'CAPTCHA_EXPIRED')
        await login(current, 'OK')
        await login(current, 'CAPTCHA_EXPIRED')
        assert (await client.get('/auth/me')).status_code == 200
        assert (await client.post('/auth/logout')).status_code == 200
        assert (await client.get('/auth/me')).status_code == 401
        print('PASS refresh invalidation, login, single consumption, restore and logout')
        body = await challenge()
        await login(dict(body, captcha_code='0000'), 'CAPTCHA_INVALID')
        await login(body, 'CAPTCHA_EXPIRED')
        print('PASS incorrect answer consumes challenge')
    await redis.aclose()


if __name__ == '__main__':
    asyncio.run(main())
