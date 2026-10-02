"""Create the model catalog table."""
from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261001_add_models'
down_revision: str | None = '20260929_add_users'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the platform model catalog."""
    op.create_table(
        'boagent_models',
        sa.Column('model_id', sa.String(length=32), nullable=False),
        sa.Column('provider', sa.String(length=50), nullable=False),
        sa.Column('model_kind', sa.String(length=20), server_default='chat', nullable=False),
        sa.Column('base_url', sa.String(length=1024), nullable=False),
        sa.Column('model_name', sa.String(length=255), nullable=False),
        sa.Column('model_alias', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('api_key_ciphertext', sa.Text(), nullable=True),
        sa.Column('enabled', sa.SmallInteger(), server_default='0', nullable=False),
        sa.Column('tags', sa.JSON(), nullable=False),
        sa.Column(
            'probe_status',
            sa.String(length=20),
            server_default='unknown',
            nullable=False,
        ),
        sa.Column('probe_result', sa.JSON(), nullable=True),
        sa.Column('confirmed_capabilities', sa.JSON(), nullable=False),
        sa.Column('last_probe_at', sa.BigInteger(), nullable=True),
        sa.Column('last_probe_error', sa.String(length=1000), nullable=True),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
        sa.Column('updated_at', sa.BigInteger(), nullable=False),
        sa.Column('deleted_at', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('model_id', name='pk_boagent_models'),
    )
    op.create_index(
        'idx_boagent_models_visible',
        'boagent_models',
        ['enabled', 'deleted_at'],
        unique=False,
    )
    op.create_index(
        'idx_boagent_models_admin_filter',
        'boagent_models',
        ['provider', 'probe_status', 'enabled'],
        unique=False,
    )


def downgrade() -> None:
    """Drop the platform model catalog."""
    op.drop_index('idx_boagent_models_admin_filter', table_name='boagent_models')
    op.drop_index('idx_boagent_models_visible', table_name='boagent_models')
    op.drop_table('boagent_models')
