"""Create the users account table."""
from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20260929_add_users'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create user accounts."""
    op.create_table(
        'boagent_users',
        sa.Column('user_id', sa.String(length=32), nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('nickname', sa.String(length=100), nullable=False),
        sa.Column('role', sa.String(length=30), server_default='user', nullable=False),
        sa.Column('status', sa.SmallInteger(), server_default='1', nullable=False),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
        sa.Column('updated_at', sa.BigInteger(), nullable=False),
        sa.Column('deleted_at', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('user_id', name='pk_boagent_users'),
        sa.UniqueConstraint('username', name='uq_boagent_users_username'),
        sa.UniqueConstraint('email', name='uq_boagent_users_email'),
    )


def downgrade() -> None:
    """Drop user accounts."""
    op.drop_table('boagent_users')
