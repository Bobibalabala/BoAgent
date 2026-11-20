"""Add per-turn attachment metadata to formal turns."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261118_turn_attachments_json'
down_revision: str | None = '20261023_agent_workspace_enabled'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the nullable JSON attachment snapshot column."""
    op.add_column(
        'boagent_turns',
        sa.Column('attachments', sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    """Remove the per-turn attachment metadata column."""
    op.drop_column('boagent_turns', 'attachments')
