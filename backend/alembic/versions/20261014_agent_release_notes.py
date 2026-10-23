"""Add release notes to immutable Agent publication records."""

from typing import Sequence

from alembic import context
from alembic import op
import sqlalchemy as sa

revision: str = '20261014_agent_release_notes'
down_revision: str | None = '20261012_agent_mcp_bindings'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the release note column when it is not already present."""
    if context.is_offline_mode():
        op.add_column(
            'boagent_agent_published',
            sa.Column('release_note', sa.String(length=500), nullable=True),
        )
        return
    columns = {
        column['name']
        for column in sa.inspect(op.get_bind()).get_columns('boagent_agent_published')
    }
    if 'release_note' not in columns:
        op.add_column(
            'boagent_agent_published',
            sa.Column('release_note', sa.String(length=500), nullable=True),
        )


def downgrade() -> None:
    """Remove the release note column when it exists."""
    if context.is_offline_mode():
        op.drop_column('boagent_agent_published', 'release_note')
        return
    columns = {
        column['name']
        for column in sa.inspect(op.get_bind()).get_columns('boagent_agent_published')
    }
    if 'release_note' in columns:
        op.drop_column('boagent_agent_published', 'release_note')
