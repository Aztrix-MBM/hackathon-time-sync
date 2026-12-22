import os
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker


def normalize_database_url(url: str) -> str:
    """Normalize PostgreSQL URLs to use the psycopg v3 SQLAlchemy dialect."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


def get_connect_args(url: str) -> dict:
    """Return SQLAlchemy connect_args; check_same_thread is SQLite-only."""
    if url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


RAW_DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hackathon_sync.db")
DATABASE_URL = normalize_database_url(RAW_DATABASE_URL)

engine = create_engine(DATABASE_URL, connect_args=get_connect_args(DATABASE_URL))
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """Provide a transactional database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
