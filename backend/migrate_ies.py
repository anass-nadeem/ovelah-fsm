"""Copy a verified IES SQLite snapshot into a new, Alembic-initialized PostgreSQL database."""
import argparse
from contextlib import closing
from datetime import date, datetime, timezone
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

import sqlalchemy as sa


BACKEND = Path(__file__).resolve().parent
TRANSIENT = {"account_tokens", "auth_limits"}


class MigrationError(Exception):
    pass


def restore_branches(source):
    """Restore missing branch IDs only when original document snapshots agree."""
    missing = source.execute("""
        SELECT d.branch_id, d.customer_id, d.branch_name, d.company_id
        FROM (
            SELECT branch_id, customer_id, branch_name, company_id FROM quotations
            UNION
            SELECT branch_id, customer_id, branch_name, company_id FROM invoices
        ) d
        WHERE d.branch_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM branches b WHERE b.id=d.branch_id AND b.company_id=d.company_id
        )
    """).fetchall()
    if len({row[0] for row in missing}) != len(missing):
        raise MigrationError("Conflicting snapshots identify the same missing branch.")
    for branch_id, customer_id, name, company_id in missing:
        if not name.strip() or not source.execute(
            "SELECT 1 FROM customers WHERE id=? AND company_id=?", (customer_id, company_id)
        ).fetchone():
            raise MigrationError("A missing branch needs a verified customer and name.")
        existing = source.execute("""
            SELECT 1 FROM branches WHERE id=? OR
                (company_id=? AND customer_id=? AND lower(trim(name))=lower(trim(?)))
        """, (branch_id, company_id, customer_id, name)).fetchone()
        if existing:
            raise MigrationError("A missing branch already has a possible match. Review the branch mapping.")
        source.execute("INSERT INTO branches (id,customer_id,name,company_id) VALUES (?,?,?,?)",
                       (branch_id, customer_id, name, company_id))
    if source.execute("PRAGMA foreign_key_check").fetchone():
        raise MigrationError("The snapshot has unresolved foreign key references.")
    return len(missing)


def typed(value, column):
    if value is None:
        return None
    kind = column.type
    if isinstance(kind, sa.Boolean):
        if value not in (0, 1):
            raise MigrationError("The snapshot contains an invalid boolean.")
        return bool(value)
    if isinstance(kind, sa.Numeric):
        number = Decimal(str(value))
        rounded = number.quantize(Decimal(1).scaleb(-kind.scale))
        if number != rounded and (not isinstance(value, float) or abs(number - rounded) > Decimal("0.00000001")):
            raise MigrationError("A numeric value exceeds the PostgreSQL column precision.")
        return rounded
    if isinstance(kind, sa.DateTime):
        stamp = datetime.fromisoformat(value)
        return stamp.astimezone(timezone.utc).replace(tzinfo=None) if stamp.tzinfo else stamp
    if isinstance(kind, sa.Date):
        return date.fromisoformat(value)
    if isinstance(kind, sa.JSON):
        return json.loads(value)
    return value


def add_digest(digest, row):
    digest.update(json.dumps(list(row), sort_keys=True, default=str, separators=(",", ":")).encode())
    digest.update(b"\n")


def copy_table(source, connection, table):
    quote = connection.dialect.identifier_preparer.quote_identifier
    names = list(table.c.keys())
    order = list(table.primary_key.columns)
    json_columns = {index: column for index, column in enumerate(table.c)
                    if isinstance(column.type, sa.JSON)}
    source_fields = {field[1] for field in source.execute("SELECT * FROM pragma_table_info(?)", (table.name,))}
    if set(names) != source_fields or not order:
        raise MigrationError(f"Schema mismatch in {table.name}. Upgrade both databases with the same code.")
    cursor = source.execute(
        f"SELECT {', '.join(map(quote, names))} FROM {quote(table.name)} "
        f"ORDER BY {', '.join(quote(col.name) for col in order)}"
    )
    expected = sha256()
    count = 0
    while batch := cursor.fetchmany(500):
        prepared = []
        for row in batch:
            values = [typed(value, column) for value, column in zip(row, table.c)]
            if table.name == "companies":
                values[names.index("credentials")] = None
            add_digest(expected, values + [row[index] is None for index in json_columns])
            record = dict(zip(names, values))
            for index, column in json_columns.items():
                if row[index] is None:
                    record[column.name] = sa.null()
            prepared.append(record)
        connection.execute(table.insert(), prepared)
        count += len(prepared)

    actual = sha256()
    selected = sa.select(table, *(column.is_(None) for column in json_columns.values())).order_by(*order)
    verified = 0
    with connection.execution_options(yield_per=500).execute(selected) as inserted:
        for row in inserted:
            add_digest(actual, row)
            verified += 1
    connection.execution_options(yield_per=None, stream_results=False)
    if count != verified or expected.digest() != actual.digest():
        raise MigrationError(f"PostgreSQL verification failed for {table.name}.")
    for column in order:
        if column.identity is not None:
            maximum = connection.scalar(sa.select(sa.func.max(column))) or 0
            connection.exec_driver_sql(
                f"ALTER TABLE {quote(table.name)} ALTER COLUMN {quote(column.name)} RESTART WITH {maximum + 1}"
            )
    return count


def transfer(source, engine):
    with engine.begin() as connection:
        metadata = sa.MetaData()
        metadata.reflect(bind=connection)
        tables = metadata.sorted_tables
        quote = connection.dialect.identifier_preparer.quote_identifier
        if not {"alembic_version", "companies", "invoices", "users"}.issubset(metadata.tables):
            raise MigrationError("Initialize a fresh PostgreSQL database with Alembic before copying.")
        connection.exec_driver_sql(
            "LOCK TABLE " + ", ".join(quote(table.name) for table in tables) + " IN ACCESS EXCLUSIVE MODE"
        )
        if connection.scalar(sa.select(metadata.tables["alembic_version"].c.version_num)) != source.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone()[0]:
            raise MigrationError("The databases have different Alembic revisions.")
        source_tables = {t for t, in source.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        if set(metadata.tables) != source_tables:
            raise MigrationError("The source and target have different application tables.")
        companies = metadata.tables["companies"]
        seeded = connection.execute(sa.select(companies.c.id, companies.c.code, companies.c.credentials)).all()
        business = [table for table in tables if table.name not in {"companies", "alembic_version"}]
        if seeded != [(1, "IES", None)] or any(
            connection.scalar(sa.select(sa.literal(1)).select_from(table).limit(1)) for table in business
        ):
            raise MigrationError("The target must be a fresh PostgreSQL database with only the Alembic seed company.")
        if source.execute("SELECT id,code FROM companies").fetchall() != [(1, "IES")]:
            raise MigrationError("The source must contain only the IES tenant.")
        connection.execute(companies.delete())
        return {table.name: copy_table(source, connection, table)
                for table in tables if table.name not in TRANSIENT | {"alembic_version"}}


def migrate(source, target_url):
    url = sa.make_url(target_url)
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        raise MigrationError("Use an empty PostgreSQL target.")
    engine = sa.create_engine(url.set(drivername="postgresql+psycopg"), hide_parameters=True)
    try:
        with TemporaryDirectory() as scratch:
            snapshot = Path(scratch) / "ies.db"
            with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
                with closing(sqlite3.connect(snapshot)) as copy:
                    original.backup(copy)
            env = dict(os.environ, OVELAH_ENV="development", DATABASE_URL="sqlite:///" + snapshot.as_posix())
            env.pop("CORS_ORIGINS", None)
            subprocess.run([sys.executable, "create_database.py"], cwd=BACKEND, env=env, check=True)
            with closing(sqlite3.connect(snapshot)) as copy:
                if copy.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                    raise MigrationError("The SQLite backup failed its integrity check.")
                recovered = restore_branches(copy)
                counts = transfer(copy, engine)
        return recovered, counts
    finally:
        engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Path to the existing SQLite source opened read-only")
    args = parser.parse_args()
    try:
        recovered, counts = migrate(args.source, os.environ["DATABASE_URL"])
    except MigrationError as exc:
        parser.exit(1, f"{exc}\n")
    except (KeyError, ValueError, sqlite3.Error, sa.exc.SQLAlchemyError, subprocess.SubprocessError):
        parser.exit(1, "Transfer failed. Check the PostgreSQL connection, Alembic revision and source backup.\n")
    print(f"Verified {sum(counts.values())} records across {len(counts)} PostgreSQL tables.")
    print(f"Restored {recovered} historical branches on the import copy. Existing sessions were cleared.")
