"""Add enabled state to Agent records."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261005_add_agent_enabled'
down_revision: str | None = '20261005_add_agent_type'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the enabled state and initialize existing Agents as enabled."""
    with op.batch_alter_table('boagent_agents') as batch_op:
        batch_op.add_column(
            sa.Column(
                'enabled',
                sa.SmallInteger(),
                server_default='1',
                nullable=False,
            )
        )


def downgrade() -> None:
    """Remove the Agent enabled state."""
    with op.batch_alter_table('boagent_agents') as batch_op:
        batch_op.drop_column('enabled')
