"""Agent 数据库迁移。"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261004_add_agents'
down_revision: str | None = '20261001_add_models'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the Agent edit-state table."""
    op.create_table(
        'boagent_agents',
        sa.Column('agent_id', sa.String(length=32), nullable=False),
        sa.Column('owner_id', sa.String(length=32), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('status', sa.String(length=20), server_default='draft', nullable=False),
        sa.Column('model_id', sa.String(length=32), nullable=True),
        sa.Column('model_config', sa.JSON(), nullable=False),
        sa.Column('agent_config', sa.JSON(), nullable=False),
        sa.Column('system_prompt', sa.Text(), nullable=True),
        sa.Column('tool_ids', sa.JSON(), nullable=False),
        sa.Column('mcp_ids', sa.JSON(), nullable=False),
        sa.Column('skill_ids', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
        sa.Column('updated_at', sa.BigInteger(), nullable=False),
        sa.Column('deleted_at', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('agent_id', name='pk_boagent_agents'),
    )
    op.create_index(
        'idx_boagent_agents_owner_visible',
        'boagent_agents',
        ['owner_id', 'deleted_at', 'status'],
        unique=False,
    )
    op.create_index(
        'idx_boagent_agents_name',
        'boagent_agents',
        ['name', 'agent_id'],
        unique=False,
    )


def downgrade() -> None:
    """Drop the Agent edit-state table."""
    op.drop_index('idx_boagent_agents_name', table_name='boagent_agents')
    op.drop_index('idx_boagent_agents_owner_visible', table_name='boagent_agents')
    op.drop_table('boagent_agents')
