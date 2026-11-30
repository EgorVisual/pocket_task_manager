import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.schema import CreateSchema
from sqlalchemy.ext.asyncio import create_async_engine

from db.models import Base
from core.config import SETTINGS


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=SETTINGS.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema=SETTINGS.database_schema,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        version_table_schema=SETTINGS.database_schema,
    )

    with context.begin_transaction():
        context.run_migrations()


def create_schema(connection: Connection) -> None:
    connection.execute(CreateSchema(SETTINGS.database_schema, if_not_exists=True))


async def run_async_migrations() -> None:
    connectable = create_async_engine(SETTINGS.database_url, poolclass=pool.NullPool)

    async with connectable.begin() as connection:
        await connection.run_sync(create_schema)

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
