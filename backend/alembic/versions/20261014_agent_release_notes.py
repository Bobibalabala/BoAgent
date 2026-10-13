"""Add release notes to immutable Agent publication records."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261014_agent_release_notes'
down_revision: str | None = '20261012_agent_mcp_bindings'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add an optional release note to Agent publication records."""
    op.add_column(
        'boagent_agent_published',
        sa.Column('release_note', sa.String(length=500), nullable=True),
    )


def downgrade() -> None:
    """Remove release notes from Agent publication records."""
    op.drop_column('boagent_agent_published', 'release_note')
