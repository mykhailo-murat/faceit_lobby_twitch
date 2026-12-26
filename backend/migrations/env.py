from alembic import context
from sqlalchemy import create_engine, pool

from app.channels import models  # noqa: F401 -- register channel tables
from app.db import Base, enable_sqlite_foreign_keys, get_database_url
from app.matches import models as match_models  # noqa: F401 -- register match tables
from app.statistics import models as stats_models  # noqa: F401

database_url = context.config.attributes.get("database_url", get_database_url())

if context.is_offline_mode():
    context.configure(url=database_url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(database_url, poolclass=pool.NullPool)
    enable_sqlite_foreign_keys(engine)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=Base.metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()
