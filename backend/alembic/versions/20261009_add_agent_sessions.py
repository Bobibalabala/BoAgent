"""Persist published Agent Sessions and Turns."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261009_add_agent_sessions'
down_revision: str | None = '20261008_add_agent_published'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create published conversation asset tables."""
    op.create_table(
        'boagent_sessions',
        sa.Column('session_id', sa.String(length=32), nullable=False),
        sa.Column('owner_id', sa.String(length=32), nullable=False),
        sa.Column('agent_id', sa.String(length=32), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=True),
        sa.Column('deleted_at', sa.BigInteger(), nullable=True),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
        sa.Column('updated_at', sa.BigInteger(), nullable=False),
        sa.Column('last_turn_at', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('session_id', name='pk_boagent_sessions'),
    )
    op.create_index(
        'idx_boagent_sessions_owner_updated',
        'boagent_sessions',
        ['owner_id', 'updated_at'],
        unique=False,
    )
    op.create_index(
        'idx_boagent_sessions_agent_owner',
        'boagent_sessions',
        ['agent_id', 'owner_id'],
        unique=False,
    )
    op.create_table(
        'boagent_turns',
        sa.Column('turn_id', sa.String(length=32), nullable=False),
        sa.Column('session_id', sa.String(length=32), nullable=False),
        sa.Column('agent_id', sa.String(length=32), nullable=False),
        sa.Column('agent_version_id', sa.String(length=32), nullable=False),
        sa.Column('turn_index', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('query', sa.JSON(), nullable=False),
        sa.Column('answer', sa.JSON(), nullable=True),
        sa.Column('usage', sa.JSON(), nullable=True),
        sa.Column('error_code', sa.String(length=64), nullable=True),
        sa.Column('error_message', sa.String(length=500), nullable=True),
        sa.Column('started_at', sa.BigInteger(), nullable=False),
        sa.Column('completed_at', sa.BigInteger(), nullable=True),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint('turn_id', name='pk_boagent_turns'),
        sa.UniqueConstraint(
            'session_id',
            'turn_index',
            name='uq_boagent_turns_session_index',
        ),
    )
    op.create_index(
        'idx_boagent_turns_session_index',
        'boagent_turns',
        ['session_id', 'turn_index'],
        unique=False,
    )
    op.create_index(
        'idx_boagent_turns_session_status',
        'boagent_turns',
        ['session_id', 'status'],
        unique=False,
    )
    op.create_index(
        'idx_boagent_turns_session_turn',
        'boagent_turns',
        ['session_id', 'turn_id'],
        unique=False,
    )


def downgrade() -> None:
    """Drop published conversation asset tables."""
    op.drop_index(
        'idx_boagent_turns_session_turn',
        table_name='boagent_turns',
    )
    op.drop_index(
        'idx_boagent_turns_session_status',
        table_name='boagent_turns',
    )
    op.drop_index(
        'idx_boagent_turns_session_index',
        table_name='boagent_turns',
    )
    op.drop_table('boagent_turns')
    op.drop_index(
        'idx_boagent_sessions_agent_owner',
        table_name='boagent_sessions',
    )
    op.drop_index(
        'idx_boagent_sessions_owner_updated',
        table_name='boagent_sessions',
    )
    op.drop_table('boagent_sessions')
