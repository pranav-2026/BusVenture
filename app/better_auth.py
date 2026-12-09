import os
import secrets
from flask import current_app, g, request, abort
from flask_login import login_user, current_user as flask_current_user

BETTER_AUTH_JWKS_URL = os.environ.get('BETTER_AUTH_JWKS_URL', '')
BETTER_AUTH_ISSUER = os.environ.get('BETTER_AUTH_ISSUER', '')
BETTER_AUTH_AUDIENCE = os.environ.get('BETTER_AUTH_AUDIENCE', '')
# Deprecated: the previous invented introspection endpoint is no longer used.
BETTER_AUTH_VERIFICATION_URL = os.environ.get('BETTER_AUTH_VERIFICATION_URL', '')


def _https_required(url):
    if not url:
        return False
    if url.startswith('https://'):
        return True
    return url.startswith('http://127.0.0.1') or url.startswith('http://localhost')


def _decode_jwt(token):
    """Verify a Better Auth JWT-plugin token locally via JWKS (documented method).

    Fails closed unless JWKS URL, issuer and audience are all configured.
    Signature, issuer, audience and expiry are verified by PyJWT; expiry is
    mandatory (missing exp is rejected by requiring it via options).
    """
    import jwt as pyjwt

    if not (BETTER_AUTH_JWKS_URL and BETTER_AUTH_ISSUER and BETTER_AUTH_AUDIENCE):
        current_app.logger.error('Better Auth JWT verification not configured (JWKS URL/issuer/audience)')
        return None
    if not _https_required(BETTER_AUTH_JWKS_URL):
        current_app.logger.error('Better Auth JWKS URL must use HTTPS')
        return None
    client = pyjwt.PyJWKClient(BETTER_AUTH_JWKS_URL, cache_keys=True, lifespan=3600)
    signing_key = client.get_signing_key_from_jwt(token)
    return pyjwt.decode(
        token,
        signing_key,
        algorithms=['EdDSA', 'ES256', 'ES384', 'ES512', 'RS256', 'RS384', 'RS512', 'PS256', 'PS384', 'PS512'],
        issuer=BETTER_AUTH_ISSUER,
        audience=BETTER_AUTH_AUDIENCE,
        options={'require': ['exp', 'iss', 'aud']},
    )


def verify_better_auth_token(token):
    """Verify a Better Auth Bearer token and return the mapped app user, or None.

    Only JWT-plugin tokens verified via JWKS are accepted (documented for
    external services). Session-cookie tokens and opaque OAuth tokens are NOT
    accepted here; they require the provider's server-side getSession /
    introspection in the auth service itself, which this Flask app cannot call
    securely without provider configuration. Fails closed when unconfigured.
    """
    if not token:
        return None
    try:
        claims = _decode_jwt(token)
        if claims is not None:
            if isinstance(claims.get('user'), dict):
                data = claims['user']
            else:
                data = claims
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
