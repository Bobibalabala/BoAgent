"""Create the MCP connection catalog table."""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261011_add_mcps'
down_revision: str | None = '20261010_add_tools'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the single-table MCP catalog."""
    op.create_table(
        'boagent_mcps',
        sa.Column('mcp_id', sa.String(length=64), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=1000), nullable=True),
        sa.Column('tool_namespace', sa.String(length=64), nullable=False),
        sa.Column('transport', sa.String(length=20), nullable=False),
        sa.Column('url', sa.String(length=2048), nullable=True),
        sa.Column('command', sa.String(length=512), nullable=True),
        sa.Column('args', sa.JSON(), nullable=False),
        sa.Column('env', sa.JSON(), nullable=False),
        sa.Column('cwd', sa.String(length=2048), nullable=True),
        sa.Column('headers', sa.JSON(), nullable=False),
        sa.Column('auth_config', sa.JSON(), nullable=False),
        sa.Column('timeout', sa.Float(), server_default='30', nullable=False),
        sa.Column('enabled', sa.SmallInteger(), server_default='1', nullable=False),
        sa.Column('latest_discovery', sa.JSON(), nullable=True),
        sa.Column('created_by', sa.String(length=32), nullable=True),
        sa.Column('created_at', sa.BigInteger(), nullable=False),
        sa.Column('updated_at', sa.BigInteger(), nullable=False),
        sa.Column('deleted_at', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('mcp_id', name='pk_boagent_mcps'),
        sa.UniqueConstraint('name', name='uq_boagent_mcps_name'),
        sa.UniqueConstraint('tool_namespace', name='uq_boagent_mcps_namespace'),
        sa.CheckConstraint(
            "transport IN ('sse', 'streamable_http', 'stdio')",
            name='ck_boagent_mcps_transport',
        ),
    )


def downgrade() -> None:
    """Drop the MCP catalog."""
    op.drop_table('boagent_mcps')
