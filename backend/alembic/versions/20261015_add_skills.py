"""Create the Skill catalog table."""

from typing import Sequence

from alembic import context
from alembic import op
import sqlalchemy as sa

revision: str = '20261015_add_skills'
down_revision: str | None = '20261014_agent_release_notes'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the Skill catalog and its owner index when missing."""
    if context.is_offline_mode():
        op.create_table(
            'boagent_skills',
            sa.Column('skill_id', sa.String(length=32), nullable=False),
            sa.Column('owner_id', sa.String(length=32), nullable=False),
            sa.Column('name', sa.String(length=64), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('is_public', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('status', sa.SmallInteger(), server_default='1', nullable=False),
            sa.Column('files', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
            sa.PrimaryKeyConstraint('skill_id'),
        )
        op.create_index('ix_boagent_skills_owner_id', 'boagent_skills', ['owner_id'])
        return
    inspector = sa.inspect(op.get_bind())
    if 'boagent_skills' not in inspector.get_table_names():
        op.create_table(
            'boagent_skills',
            sa.Column('skill_id', sa.String(length=32), nullable=False),
            sa.Column('owner_id', sa.String(length=32), nullable=False),
            sa.Column('name', sa.String(length=64), nullable=False),
            sa.Column('description', sa.Text(), nullable=False),
            sa.Column('is_public', sa.Boolean(), server_default='0', nullable=False),
            sa.Column('status', sa.SmallInteger(), server_default='1', nullable=False),
            sa.Column('files', sa.JSON(), nullable=False),
            sa.Column('created_at', sa.BigInteger(), nullable=False),
            sa.Column('updated_at', sa.BigInteger(), nullable=False),
            sa.PrimaryKeyConstraint('skill_id'),
        )
    indexes = {
        index['name']
        for index in sa.inspect(op.get_bind()).get_indexes('boagent_skills')
    }
    if 'ix_boagent_skills_owner_id' not in indexes:
        op.create_index('ix_boagent_skills_owner_id', 'boagent_skills', ['owner_id'])


def downgrade() -> None:
    """Remove the Skill catalog and its owner index when present."""
    inspector = sa.inspect(op.get_bind())
    if 'boagent_skills' not in inspector.get_table_names():
        return
    indexes = {
        index['name']
        for index in sa.inspect(op.get_bind()).get_indexes('boagent_skills')
    }
    if 'ix_boagent_skills_owner_id' in indexes:
        op.drop_index('ix_boagent_skills_owner_id', table_name='boagent_skills')
    if 'boagent_skills' in sa.inspect(op.get_bind()).get_table_names():
        op.drop_table('boagent_skills')
