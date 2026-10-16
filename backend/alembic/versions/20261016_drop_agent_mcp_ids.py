"""Remove the obsolete Agent MCP ID array."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261016_drop_agent_mcp_ids'
down_revision: str | None = '20261015_add_skills'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Drop the legacy mcp_ids column after switching to mcp_bindings."""
    inspector = sa.inspect(op.get_bind())
    columns = {column['name'] for column in inspector.get_columns('boagent_agents')}
    if 'mcp_ids' in columns:
        op.drop_column('boagent_agents', 'mcp_ids')


def downgrade() -> None:
    """Restore the removed legacy column for downgrade compatibility."""
    op.add_column(
        'boagent_agents',
        sa.Column('mcp_ids', sa.JSON(), nullable=True),
    )
