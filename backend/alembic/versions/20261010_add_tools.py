"""Create the tool catalog table."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261010_add_tools'
down_revision: str | None = '20261009_add_agent_sessions'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the unified builtin and HTTP tool catalog."""
    op.create_table(
        'boagent_tools',
        sa.Column('tool_id', sa.String(length=64), nullable=False),
        sa.Column('tool_type', sa.String(length=20), nullable=False),
        sa.Column('name', sa.String(length=64), nullable=False),
        sa.Column('description', sa.String(length=1000), nullable=False),
        sa.Column('input_schema', sa.JSON(), nullable=False),
        sa.Column('config', sa.JSON(), nullable=False),
        sa.Column('enabled', sa.SmallInteger(), server_default='1', nullable=False),
        sa.Column(
            'implementation_available',
            sa.SmallInteger(),
            server_default='1',
            nullable=False,
        ),
        sa.Column('version', sa.SmallInteger(), server_default='1', nullable=False),
        sa.Column('created_by', sa.String(length=32), nullable=True),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
        sa.Column('updated_at', sa.BigInteger(), nullable=False),
        sa.Column('deleted_at', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('tool_id', name='pk_boagent_tools'),
        sa.UniqueConstraint('name', name='uq_boagent_tools_name'),
        sa.CheckConstraint(
            "tool_type IN ('builtin', 'http')",
            name='ck_boagent_tools_type',
        ),
    )
    op.create_index(
        'idx_boagent_tools_type_enabled',
        'boagent_tools',
        ['tool_type', 'enabled'],
        unique=False,
    )


def downgrade() -> None:
    """Drop the unified tool catalog."""
    op.drop_index('idx_boagent_tools_type_enabled', table_name='boagent_tools')
    op.drop_table('boagent_tools')
