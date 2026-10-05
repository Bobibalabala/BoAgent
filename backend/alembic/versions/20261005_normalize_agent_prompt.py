"""将 Agent Prompt 从文本迁移为 JSON 对象。"""

from typing import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = '20261005_normalize_agent_prompt'
down_revision: str | None = '20261005_add_agent_enabled'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """将现有系统提示词迁移到 prompt JSON 字段。"""
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    columns = {column['name'] for column in inspector.get_columns('boagent_agents')}
    if 'prompt' not in columns:
        with op.batch_alter_table('boagent_agents') as batch_op:
            batch_op.add_column(sa.Column('prompt', sa.JSON(), nullable=True))

    columns = {column['name'] for column in inspector.get_columns('boagent_agents')}
    if 'system_prompt' in columns:
        agents = sa.table(
            'boagent_agents',
            sa.column('agent_id', sa.String()),
            sa.column('system_prompt', sa.Text()),
            sa.column('prompt', sa.JSON()),
        )
        rows = connection.execute(
            sa.select(agents.c.agent_id, agents.c.system_prompt)
        ).all()
        for agent_id, system_prompt in rows:
            connection.execute(
                agents.update()
                .where(agents.c.agent_id == agent_id)
                .values(prompt={'system': system_prompt, 'developer': None})
            )

    inspector = sa.inspect(connection)
    columns = {column['name'] for column in inspector.get_columns('boagent_agents')}
    if 'system_prompt' in columns:
        with op.batch_alter_table('boagent_agents') as batch_op:
            batch_op.alter_column(
                'prompt',
                existing_type=sa.JSON(),
                nullable=False,
            )
            batch_op.drop_column('system_prompt')


def downgrade() -> None:
    """将 prompt.system 恢复为旧的系统提示词列。"""
    with op.batch_alter_table('boagent_agents') as batch_op:
        batch_op.add_column(sa.Column('system_prompt', sa.Text(), nullable=True))

    connection = op.get_bind()
    agents = sa.table(
        'boagent_agents',
        sa.column('agent_id', sa.String()),
        sa.column('prompt', sa.JSON()),
    )
    rows = connection.execute(sa.select(agents.c.agent_id, agents.c.prompt)).all()
    for agent_id, prompt in rows:
        system_prompt = prompt.get('system') if isinstance(prompt, dict) else None
        connection.execute(
            agents.update()
            .where(agents.c.agent_id == agent_id)
            .values(system_prompt=system_prompt)
        )

    with op.batch_alter_table('boagent_agents') as batch_op:
        batch_op.drop_column('prompt')
