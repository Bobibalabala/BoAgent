"""Add agent type to editable Agent records."""
from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261005_add_agent_type'
down_revision: str | None = '20261004_add_agents'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the runtime behavior type with a ReAct default."""
    with op.batch_alter_table('boagent_agents') as batch_op:
        batch_op.add_column(
            sa.Column(
                'agent_type',
                sa.String(length=20),
                server_default='react',
                nullable=False,
            )
        )


def downgrade() -> None:
    """Remove the editable Agent behavior type."""
    with op.batch_alter_table('boagent_agents') as batch_op:
        batch_op.drop_column('agent_type')
