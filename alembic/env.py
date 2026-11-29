from sqlalchemy import create_engine

from alembic import context
from apps.api.settings import Settings

url = context.config.get_main_option("sqlalchemy.url") or Settings().database_url

with create_engine(url).connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
    connection.commit()
