"""Add persistent workspace capability to Agent definitions."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261023_agent_workspace_enabled'
down_revision: str | None = '20261012_agent_mcp_bindings'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Enable the workspace capability for existing Agents by default."""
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
    """Remove the workspace capability flag."""
    op.drop_column('boagent_agents', 'workspace_enabled')
