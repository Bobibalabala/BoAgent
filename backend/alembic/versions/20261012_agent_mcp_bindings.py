"""Add Agent MCP binding JSON and migrate legacy IDs."""

from json import dumps
from json import loads
from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261012_agent_mcp_bindings'
down_revision: str | None = '20261011_add_mcps'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add mcp_bindings and convert legacy MCP ID arrays to wildcard bindings."""
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    columns = {
        column['name']
        for column in inspector.get_columns('boagent_agents')
    }
    if 'mcp_bindings' not in columns:
        op.add_column(
            'boagent_agents',
            sa.Column('mcp_bindings', sa.JSON(), nullable=True),
        )
    connection = op.get_bind()
    rows = connection.execute(
        sa.text('SELECT agent_id, mcp_ids FROM boagent_agents')
    ).mappings()
    for row in rows:
        raw_ids = row['mcp_ids']
        if isinstance(raw_ids, str):
            try:
                raw_ids = loads(raw_ids)
            except (TypeError, ValueError):
                raw_ids = []
        if not isinstance(raw_ids, list):
            raw_ids = []
        bindings = [
            {'mcp_id': mcp_id, 'allowed_tools': ['*']}
            for mcp_id in raw_ids
            if isinstance(mcp_id, str) and mcp_id.strip()
        ]
        connection.execute(
            sa.text(
                'UPDATE boagent_agents SET mcp_bindings = :bindings WHERE agent_id = :agent_id'
            ),
            {'agent_id': row['agent_id'], 'bindings': dumps(bindings)},
        )
    # MySQL 不允许 JSON 列设置默认值，也不需要再执行 MODIFY COLUMN。
    # 保持数据库列可空以兼容 MySQL 版本差异；应用层和 ORM 保证其始终写入数组。


def downgrade() -> None:
    """Drop the Agent MCP binding column."""
    op.drop_column('boagent_agents', 'mcp_bindings')
