import importlib

import pytest


def _reload_config(monkeypatch, env):
    for key in ("NEON_DATABASE_URL", "DATABASE_URL"):
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    import config as cfg

    importlib.reload(cfg)
    return cfg


@pytest.mark.parametrize("raw,expected", [
    ("postgres://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
    ("postgresql://u:p@host/db?sslmode=require", "postgresql+psycopg://u:p@host/db?sslmode=require"),
    ("postgresql+psycopg://u:p@host/db", "postgresql+psycopg://u:p@host/db"),
    ("sqlite:////tmp/x.db", "sqlite:////tmp/x.db"),
])
def test_db_url_normalization(raw, expected, monkeypatch):
    cfg = _reload_config(monkeypatch, {"DATABASE_URL": raw})
    assert cfg.Config.SQLALCHEMY_DATABASE_URI == expected


def test_postgres_engine_options_from_database_url(monkeypatch):
    cfg = _reload_config(monkeypatch, {"DATABASE_URL": "postgresql://u:p@host/db"})
    opts = cfg.Config.SQLALCHEMY_ENGINE_OPTIONS
    assert opts["pool_size"] == 5
    assert opts["pool_timeout"] == 30
    assert opts["pool_pre_ping"] is True


def test_sqlite_default_engine_options(monkeypatch):
    cfg = _reload_config(monkeypatch, {})
    assert cfg.Config.SQLALCHEMY_DATABASE_URI.startswith("sqlite:///")
    assert cfg.Config.SQLALCHEMY_ENGINE_OPTIONS == {"pool_pre_ping": True}


def test_psycopg_driver_declared():
    with open("requirements.txt") as fh:
        content = fh.read()
    assert "psycopg[binary]" in content
    import psycopg  # noqa: F401  (installed in CI via requirements)
