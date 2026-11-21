from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from app.database import DATABASE_URL

engine = create_engine(DATABASE_URL, poolclass=NullPool)
with engine.connect() as connection:
    if connection.dialect.name == "sqlite":
        # SQLite table rebuilds require FK enforcement off on this one connection.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
        connection.exec_driver_sql("BEGIN IMMEDIATE")
        try:
            context.configure(connection=connection, transactional_ddl=True)
            context.run_migrations()
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
    else:
        context.configure(connection=connection, transactional_ddl=True)
        with context.begin_transaction():
            connection.exec_driver_sql("SELECT pg_advisory_xact_lock(614185, 1)")
            context.run_migrations()
