import asyncio, uuid
from sqlalchemy import select
from ..core.config import settings
from ..db import engine, SessionLocal, Base
from ..models.user import User
from ..services.auth import password_hash
async def main():
 if settings.app_env!='development' or not settings.seed_demo_user: raise SystemExit('demo seed is development-only')
 async with SessionLocal() as db:
  existing=(await db.execute(select(User).where(User.username==settings.demo_username))).scalar_one_or_none()
  if not existing: db.add(User(id=uuid.uuid4(),username=settings.demo_username,display_name='演示教师',password_hash=password_hash.hash(settings.demo_password)))
  await db.commit()
if __name__=='__main__': asyncio.run(main())
