"""Add per-turn generated asset metadata."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261124_turn_assets_json'
down_revision: str | None = '20261118_turn_attachments_json'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add the nullable JSON generated asset field."""
    op.add_column(
        'boagent_turns',
        sa.Column('assets', sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    """Remove the generated asset field."""
    op.drop_column('boagent_turns', 'assets')
