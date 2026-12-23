from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
revision='0001'
down_revision=None
branch_labels=None
depends_on=None
def upgrade():
    op.create_table('users',
        sa.Column('id',UUID(as_uuid=True),primary_key=True),
        sa.Column('username',sa.String(32),nullable=False,unique=True),
        sa.Column('display_name',sa.String(80),nullable=False),
        sa.Column('password_hash',sa.Text(),nullable=False),
        sa.Column('role',sa.String(16),nullable=False,server_default='teacher'),
        sa.Column('is_active',sa.Boolean(),nullable=False,server_default=sa.true()),
        sa.Column('created_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("role = 'teacher'",name='ck_users_role'))
def downgrade(): op.drop_table('users')
