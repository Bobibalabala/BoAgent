"""Drop the legacy Agent model_id column."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261125_drop_agent_model_id'
down_revision: str | None = '20261124_turn_assets_json'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Remove the legacy top-level model reference."""
    op.drop_column('boagent_agents', 'model_id')


def downgrade() -> None:
    """Restore the nullable legacy column without data backfill."""
    op.add_column(
        'boagent_agents',
        sa.Column('model_id', sa.String(length=32), nullable=True),
    )
