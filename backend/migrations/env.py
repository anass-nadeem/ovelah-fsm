from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool
from app.database import DATABASE_URL

# SQLite table rebuilds require FK enforcement off on this one connection.
# An explicit transaction includes DDL and the Alembic version stamp.
engine = create_engine(DATABASE_URL, poolclass=NullPool)
with engine.connect() as connection:
    connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
    connection.exec_driver_sql("BEGIN IMMEDIATE")
    try:
        context.configure(connection=connection, transactional_ddl=True)
        context.run_migrations()
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
