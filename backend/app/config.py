"""Process environment for the local Windows app and the packaged runtime."""
from dataclasses import dataclass, field
import os
from pathlib import Path
from urllib.parse import urlsplit

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

BACKEND_DIR = Path(__file__).resolve().parents[1]
LOCAL_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")


def parse_origin(value, *, production):
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError:
        raise RuntimeError("CORS_ORIGINS must contain valid HTTP origins.") from None
    if (url.scheme not in {"http", "https"} or not url.hostname or "*" in value
            or any(ch.isspace() for ch in value) or url.username is not None
            or url.password is not None or url.path not in {"", "/"} or url.query
            or url.fragment or "\\" in value):
        raise RuntimeError("CORS_ORIGINS must contain explicit HTTP origins.")
    if production and url.scheme != "https":
        raise RuntimeError("Production CORS origins must use HTTPS.")
    host = url.hostname
    if ":" in host:
        host = f"[{host}]"
    default_port = 443 if url.scheme == "https" else 80
    return f"{url.scheme}://{host}" + (f":{port}" if port and port != default_port else "")


@dataclass(frozen=True)
class RuntimeSettings:
    production: bool
    database_url: str = field(repr=False)
    cors_origins: tuple[str, ...]
    storage_dir: Path
    auth_config: Path

    @classmethod
    def from_env(cls, env):
        mode = env.get("OVELAH_ENV", "development")
        if mode not in {"development", "production"}:
            raise RuntimeError("OVELAH_ENV must be development or production.")
        production = mode == "production"
        database = env.get("DATABASE_URL")
        if not production and not database:
            database = env.get("INFINITY_DATABASE_URL")
        cors = env.get("CORS_ORIGINS")
        storage = env.get("OVELAH_STORAGE_DIR")
        if production and (not database or not cors or not storage):
            raise RuntimeError("Production requires DATABASE_URL, CORS_ORIGINS and OVELAH_STORAGE_DIR.")
        try:
            url = make_url(database or "sqlite:///./infinity_erp.db")
        except (ArgumentError, ValueError):
            raise RuntimeError("DATABASE_URL must be a valid SQLite or PostgreSQL URL.") from None
        if url.drivername == "postgresql":
            url = url.set(drivername="postgresql+psycopg")
        if url.drivername not in {"sqlite", "sqlite+pysqlite", "postgresql+psycopg"}:
            raise RuntimeError("Use SQLite or PostgreSQL with the psycopg driver.")
        if production and (url.get_backend_name() != "postgresql" or not url.database or not url.username):
            raise RuntimeError("Production requires an explicit PostgreSQL database and user.")
        origins = tuple(dict.fromkeys(
            parse_origin(origin.strip(), production=production) for origin in cors.split(",")
        )) if cors is not None else LOCAL_ORIGINS
        return cls(
            production=production, database_url=url.render_as_string(hide_password=False),
            cors_origins=origins, storage_dir=Path(storage) if storage else BACKEND_DIR.parent / "storage",
            auth_config=Path(env.get("OVELAH_AUTH_CONFIG_PATH") or BACKEND_DIR / "auth_config.json"),
        )


settings = RuntimeSettings.from_env(os.environ)
