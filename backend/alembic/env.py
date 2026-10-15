"""Alembic environment for the application's ORM metadata."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy import pool

from boagent.core.config.settings import settings
from boagent.core.infra.database import Base
from boagent.modules.agents.infrastructure.orm import AgentORM
from boagent.modules.agents.infrastructure.published_orm import AgentPublishedORM
from boagent.modules.sessions.infrastructure.orm import SessionORM
from boagent.modules.sessions.infrastructure.orm import TurnORM
from boagent.modules.skills.infrastructure.orm import SkillORM
from boagent.modules.mcp.infrastructure.orm import MCPORM
from boagent.modules.models.infrastructure.orm import ModelORM
from boagent.modules.tools.infrastructure.orm import ToolORM
from boagent.modules.users.infrastructure.orm import UserORM

config = context.config
config.set_main_option('sqlalchemy.url', settings.database_url)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations without creating a database connection."""
    url = settings.database_url
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={'paramstyle': 'named'},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations with the configured synchronous database URL."""
    url = settings.database_url
    if url.startswith('mysql+aiomysql://'):
        url = url.replace('mysql+aiomysql://', 'mysql+pymysql://', 1)
    elif url.startswith('sqlite+aiosqlite://'):
        url = url.replace('sqlite+aiosqlite://', 'sqlite://', 1)

    connectable = create_engine(
        url,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
