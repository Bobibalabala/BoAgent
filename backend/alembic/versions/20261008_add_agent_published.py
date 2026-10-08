"""Persist Agent publication tables and the current version pointer."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261008_add_agent_published'
down_revision: str | None = '20261005_normalize_agent_prompt'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create Agent publication storage."""
    op.add_column(
        'boagent_agents',
        sa.Column('published_version', sa.String(length=32), nullable=True),
    )
    op.create_table(
        'boagent_agent_published',
        sa.Column('version_id', sa.String(length=32), nullable=False),
        sa.Column('agent_id', sa.String(length=32), nullable=False),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('snapshot', sa.JSON(), nullable=False),
        sa.Column('published_by', sa.String(length=32), nullable=False),
        sa.Column('published_at', sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint('version_id', name='pk_boagent_agent_published'),
        sa.UniqueConstraint(
            'agent_id',
            'version',
            name='uq_boagent_agent_published_agent_version',
        ),
    )
    op.create_index(
        'idx_boagent_agent_published_agent_version',
        'boagent_agent_published',
        ['agent_id', 'version'],
        unique=False,
    )


def downgrade() -> None:
    """Drop Agent publication storage."""
    op.drop_index(
        'idx_boagent_agent_published_agent_version',
        table_name='boagent_agent_published',
    )
    op.drop_table('boagent_agent_published')
    op.drop_column('boagent_agents', 'published_version')
