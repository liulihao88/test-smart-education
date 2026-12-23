import uuid
from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, func, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from ..db import Base
class User(Base):
 __tablename__='users'
 __table_args__=(CheckConstraint("role = 'teacher'", name='ck_users_role'),)
 id: Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
 username: Mapped[str]=mapped_column(String(32), unique=True, nullable=False)
 display_name: Mapped[str]=mapped_column(String(80), nullable=False)
 password_hash: Mapped[str]=mapped_column(nullable=False)
 role: Mapped[str]=mapped_column(String(16), default='teacher', nullable=False)
 is_active: Mapped[bool]=mapped_column(Boolean, default=True, nullable=False)
 created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
 updated_at: Mapped[datetime]=mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
