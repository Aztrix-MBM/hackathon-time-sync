import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.database import get_connect_args, normalize_database_url  # noqa: E402


def test_normalize_postgres_scheme():
    assert (
        normalize_database_url("postgres://user:pass@host:5432/dbname")
        == "postgresql+psycopg://user:pass@host:5432/dbname"
    )


def test_normalize_postgresql_scheme():
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/dbname")
        == "postgresql+psycopg://user:pass@host:5432/dbname"
    )


def test_sqlite_connect_args():
    assert get_connect_args("sqlite:///./hackathon_sync.db") == {"check_same_thread": False}


def test_postgres_connect_args_has_no_check_same_thread():
    args = get_connect_args("postgresql+psycopg://user:pass@host:5432/dbname")
    assert "check_same_thread" not in args
    assert args == {}
