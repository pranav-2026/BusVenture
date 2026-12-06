import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    if (os.environ.get('FLASK_ENV', '').lower() == 'production' or os.environ.get('AUTH_MODE', '').lower() == 'supabase_otp') and not os.environ.get('SECRET_KEY'):
        raise RuntimeError('Set a strong SECRET_KEY environment variable before production startup.')
    _database_url = os.environ.get('DATABASE_URL', f"sqlite:///{BASE_DIR / 'instance' / 'busventure.db'}")
    if _database_url.startswith('postgres://'):
        _database_url = _database_url.replace('postgres://', 'postgresql+psycopg://', 1)
    elif _database_url.startswith('postgresql://'):
        _database_url = _database_url.replace('postgresql://', 'postgresql+psycopg://', 1)
    SQLALCHEMY_DATABASE_URI = _database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}
    AUTH_MODE = os.environ.get('AUTH_MODE', 'password').strip().lower()
    SUPABASE_URL = os.environ.get('SUPABASE_URL', '').strip()
    SUPABASE_PUBLISHABLE_KEY = (os.environ.get('SUPABASE_PUBLISHABLE_KEY') or os.environ.get('SUPABASE_ANON_KEY', '')).strip()
    BREVO_API_KEY = os.environ.get('BREVO_API_KEY', '').strip()
    BREVO_SENDER_EMAIL = os.environ.get('BREVO_SENDER_EMAIL', '').strip()
    BREVO_SENDER_NAME = os.environ.get('BREVO_SENDER_NAME', 'BusVenture').strip()
    BREVO_REPLY_TO = os.environ.get('BREVO_REPLY_TO', '').strip()
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = os.environ.get('SESSION_COOKIE_SECURE', 'true' if os.environ.get('FLASK_ENV', '').lower() == 'production' else 'false').lower() == 'true'
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7
    SESSION_COOKIE_SAMESITE = 'Lax'
    REMEMBER_COOKIE_HTTPONLY = True
    MAX_CONTENT_LENGTH = 2 * 1024 * 1024
