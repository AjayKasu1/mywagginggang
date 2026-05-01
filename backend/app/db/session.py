import logging
import re
from collections.abc import Generator
from urllib.parse import urlparse

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

log = logging.getLogger("db")


def _normalize_db_url(url: str) -> str:
    """Railway and some hosts hand out the legacy `postgres://` scheme; SQLAlchemy
    2.x rejects it. Also force the psycopg (v3) driver since that's what we depend on.
    Raises a clear error if the URL is empty or unresolved (e.g. a Railway
    `${{Service.VAR}}` reference that didn't get substituted).
    """
    if not url:
        raise RuntimeError(
            "DATABASE_URL is empty. On Railway, set it on the web service to "
            "${{Postgres.DATABASE_URL}} via the 'Add Reference' picker (typing "
            "the literal string only works if the Postgres service is named exactly 'Postgres')."
        )
    if "${{" in url or "}}" in url:
        raise RuntimeError(
            f"DATABASE_URL still contains an unresolved reference: {url!r}. "
            "Railway didn't substitute it — most often because the referenced "
            "service name doesn't match. Open the Postgres service, confirm its "
            "name is 'Postgres' (case-sensitive), or use the 'Add Reference' picker."
        )
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


_normalized = _normalize_db_url(settings.database_url)

# Log the scheme + host so deploy failures are debuggable without leaking the password.
try:
    _parsed = urlparse(re.sub(r"^([^:]+\+[^:]+):", r"\1+x:", _normalized))  # urlparse doesn't love +psycopg
    _scheme = _normalized.split("://", 1)[0]
    _host = _parsed.hostname or "?"
    _port = _parsed.port or "?"
    _db = (_parsed.path or "").lstrip("/") or "?"
    log.warning(f"db: connecting scheme={_scheme} host={_host} port={_port} db={_db}")
except Exception as _exc:  # pragma: no cover
    log.warning(f"db: could not introspect normalized url: {_exc}")

engine = create_engine(_normalized, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
