
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.pool import NullPool

from app.core.config import settings


Base = declarative_base()

engine = None
SessionLocal = None


if settings.DATABASE_URL:
    database_url = settings.DATABASE_URL.strip()

    # PostgreSQL / Neon support
    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql+psycopg://",
            1
        )
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg://",
            1
        )

    # MySQL support
    elif database_url.startswith("mysql://"):
        database_url = database_url.replace(
            "mysql://",
            "mysql+pymysql://",
            1
        )

    connect_args = {}

    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
        if database_url.startswith("sqlite:///./"):
            from pathlib import Path
            rel_file = database_url.replace("sqlite:///./", "")
            backend_dir = Path(__file__).resolve().parent.parent.parent
            abs_db = (backend_dir / rel_file).resolve()
            database_url = f"sqlite:///{abs_db.as_posix()}"

    engine_kwargs = {
        "connect_args": connect_args,
        "pool_pre_ping": True,
    }
    if not database_url.startswith("sqlite"):
        if os.environ.get("VERCEL"):
            # Serverless Functions: avoid stale pooled connections across frozen Lambdas
            engine_kwargs["poolclass"] = NullPool
        else:
            engine_kwargs["pool_recycle"] = 300

    engine = create_engine(
        database_url,
        **engine_kwargs
    )

    SessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine
    )


def get_db():
    if SessionLocal is None:
        raise RuntimeError(
            "Database is not configured. Set DATABASE_URL."
        )

    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


def create_tables():
    if engine is None:
        raise RuntimeError("Database engine is not configured")

    import app.models

    Base.metadata.create_all(bind=engine)
