import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    if os.environ.get('FLASK_ENV', '').lower() == 'production' and not os.environ.get('SECRET_KEY'):
        raise RuntimeError('Set a strong SECRET_KEY environment variable before production startup.')

    # Database configuration: SQLite for development, PostgreSQL (Neon) for production
    # Development defaults to SQLite; production uses NEON_DATABASE_URL environment variable
    SQLALCHEMY_DATABASE_URI = os.environ.get('NEON_DATABASE_URL') or os.environ.get('DATABASE_URL', f"sqlite:///{BASE_DIR / 'instance' / 'busventure.db'}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # PostgreSQL engine options for Neon connection pooling
    if os.environ.get('NEON_DATABASE_URL'):
        SQLALCHEMY_ENGINE_OPTIONS = {
            'pool_pre_ping': True,
            'pool_size': 5,
            'max_overflow': 10,
            'pool_timeout': 30,
        }
    else:
        SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_HTTPONLY = True
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
