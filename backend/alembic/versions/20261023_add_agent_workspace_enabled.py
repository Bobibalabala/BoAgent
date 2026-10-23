"""Add persistent workspace capability to Agent definitions."""

from typing import Sequence

from alembic import context
from alembic import op
import sqlalchemy as sa

revision: str = '20261023_agent_workspace_enabled'
down_revision: str | None = '20261016_drop_agent_mcp_ids'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Enable the workspace capability for existing Agents by default."""
    if context.is_offline_mode():
        op.add_column(
            'boagent_agents',
            sa.Column(
                'workspace_enabled',
                sa.SmallInteger(),
                server_default='1',
                nullable=False,
            ),
        )
        return
    columns = {
        column['name']
        for column in sa.inspect(op.get_bind()).get_columns('boagent_agents')
    }
    if 'workspace_enabled' not in columns:
        op.add_column(
            'boagent_agents',
            sa.Column(
                'workspace_enabled',
                sa.SmallInteger(),
                server_default='1',
                nullable=False,
            ),
        )


def downgrade() -> None:
    """Remove the workspace capability flag when it exists."""
    if context.is_offline_mode():
        op.drop_column('boagent_agents', 'workspace_enabled')
        return
    columns = {
        column['name']
        for column in sa.inspect(op.get_bind()).get_columns('boagent_agents')
    }
    if 'workspace_enabled' in columns:
        op.drop_column('boagent_agents', 'workspace_enabled')
