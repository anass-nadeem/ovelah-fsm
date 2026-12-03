from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = "sqlite:///./infinity_erp.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


class Base(DeclarativeBase):
    pass


def begin_write(db):
    # Reserve the SQLite write before reading records that this transaction will update.
    db.execute(text("BEGIN IMMEDIATE"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
