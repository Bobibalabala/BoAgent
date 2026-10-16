"""Ensure the Agent MCP binding JSON exists."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261012_agent_mcp_bindings'
down_revision: str | None = '20261011_add_mcps'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the current MCP binding column when upgrading an older schema."""
    connection = op.get_bind()
    columns = {
        column['name']
        for column in sa.inspect(connection).get_columns('boagent_agents')
    }
    if 'mcp_bindings' not in columns:
        op.add_column(
            'boagent_agents',
            sa.Column('mcp_bindings', sa.JSON(), nullable=True),
        )


def downgrade() -> None:
    """Drop the Agent MCP binding column."""
    op.drop_column('boagent_agents', 'mcp_bindings')
