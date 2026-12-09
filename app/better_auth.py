import json
import os
import secrets
import urllib.request
from flask import current_app, g, request, abort
from flask_login import login_user, current_user as flask_current_user

BETTER_AUTH_PUBLIC_KEY = os.environ.get('BETTER_AUTH_PUBLIC_KEY', '')
BETTER_AUTH_VERIFICATION_URL = os.environ.get('BETTER_AUTH_VERIFICATION_URL', '')
BETTER_AUTH_CLIENT_ID = os.environ.get('BETTER_AUTH_CLIENT_ID', '')


def _verification_url_allowed(url):
    """Require HTTPS for the introspection endpoint (except local dev)."""
    if not url:
        return False
    if url.startswith('https://'):
        return True
    return url.startswith('http://127.0.0.1') or url.startswith('http://localhost')


def verify_better_auth_token(token):
    """Verify a Better Auth token via the provider-configured introspection URL.

    SECURITY NOTE: production must use the provider-documented verification
    mechanism (signature/JWKS validation with issuer, audience and expiry).
    This implementation fails closed when no verification URL is configured
    and never trusts provider-supplied roles. Do not point
    BETTER_AUTH_VERIFICATION_URL at an undocumented endpoint in production.
    """
    if not token or not BETTER_AUTH_VERIFICATION_URL:
        return None
    if not _verification_url_allowed(BETTER_AUTH_VERIFICATION_URL):
        current_app.logger.error('Better Auth verification URL must use HTTPS')
        return None
    try:
        verification_data = {'token': token, 'clientId': BETTER_AUTH_CLIENT_ID}
        verification_json = json.dumps(verification_data).encode('utf-8')
        req = urllib.request.Request(
            BETTER_AUTH_VERIFICATION_URL,
            data=verification_json,
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
        if result.get('valid') and 'user' in result:
            # Validate expiry/issuer/audience when the provider supplies them.
            import time as _time
            exp = result.get('exp') or result.get('expires_at')
            if exp is not None:
                try:
                    if float(exp) < _time.time():
                        return None
                except (TypeError, ValueError):
                    return None
            iss = result.get('iss') or result.get('issuer')
            if iss is not None and BETTER_AUTH_VERIFICATION_URL and iss not in BETTER_AUTH_VERIFICATION_URL:
                current_app.logger.warning('Better Auth issuer mismatch')
                return None
            data = result['user']
            # Never link or provision an account from an unverified email.
            email = (data.get('email') or '').strip().lower()
            if not email or not data.get('email_verified'):
                current_app.logger.warning('Better Auth identity rejected: unverified email')
                return None
            from .models import User
            from .extensions import db
            user = User.query.filter_by(email=email).first()
            if not user:
                # Role/status are NEVER taken from the identity provider payload:
                # default to passenger; operator/admin require server-side approval.
                user = User(
                    name=(data.get('name') or '').strip() or 'Passenger',
                    email=email,
                    role='passenger',
                    status='active',
                    # Disabled hash: these accounts authenticate via Better Auth only.
                    password_hash=f"betterauth${secrets.token_urlsafe(32)}",
                    loyalty_points=0,
                )
                db.session.add(user)
                try:
                    db.session.commit()
                except Exception:
                    db.session.rollback()
                    raise
            return user
    except Exception as e:
        try:
            from .extensions import db as _db
            _db.session.rollback()
        except Exception:
            pass
        current_app.logger.error(f'Better Auth verification failed: {e}')
    return None


def _get_better_auth_user(token):
    """Verify once per request; cache the result to avoid duplicate calls."""
    if not token:
        return None
    cache = getattr(g, '_ba_cache', None)
    if cache is None:
        cache = {}
        g._ba_cache = cache
    if token in cache:
        return cache[token]
    user = verify_better_auth_token(token)
    cache[token] = user
    return user


def init_better_auth_app(app):
    # Reuse the application's existing LoginManager (see app/extensions.py).
    # Its single user_loader is registered in app/__init__.py; do not register
    # a competing loader here.
    @app.before_request
    def better_auth_before_request():
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            user = _get_better_auth_user(auth_header[7:])
            if user:
                login_user(user)
                g.user = user
                return
        elif flask_current_user.is_authenticated:
            # Preserve the existing cookie session; never force a logout.
            g.user = flask_current_user._get_current_object()
            return
        from flask_login import AnonymousUserMixin
        g.user = AnonymousUserMixin()

    app.jinja_env.globals['better_auth_verified'] = lambda: g.user.is_authenticated if hasattr(g, 'user') and g.user else False


def better_auth_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        if getattr(g, 'user', None) is not None and g.user.is_authenticated:
            pass  # already authenticated by before_request
        elif auth_header.startswith('Bearer '):
            user = _get_better_auth_user(auth_header[7:])
            if user:
                login_user(user)
                g.user = user
        if not flask_current_user.is_authenticated:
            abort(401, 'Unauthorized')
        return f(*args, **kwargs)
    return decorated_function


def role_required(*allowed_roles):
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated_function(*args, **kwargs):
            current = flask_current_user
            if not current.is_authenticated:
                abort(401, 'Authentication required')
            if current.role not in allowed_roles:
                abort(403, f'Role required: {", ".join(allowed_roles)}')
            if current.role == 'operator' and current.status not in ('approved', 'active'):
                abort(403, 'Operator account must be approved')
            return f(*args, **kwargs)
        return decorated_function
    return decorator
