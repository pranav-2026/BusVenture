import os
import secrets
from flask import current_app, g, request, abort
from flask_login import current_user as flask_current_user


class _AnonymousUserMixin:
    """Anonymous user mixin with safe defaults for template rendering.

    Ensures that template expressions like {{ user.id or 'anonymous' }}
    never raise AttributeError or return None unexpectedly.
    """

    is_authenticated = False
    is_anonymous = True
    is_active = True
    get_id = lambda self: None  # type: ignore



BETTER_AUTH_JWKS_URL = os.environ.get('BETTER_AUTH_JWKS_URL', '')
BETTER_AUTH_ISSUER = os.environ.get('BETTER_AUTH_ISSUER', '')
BETTER_AUTH_AUDIENCE = os.environ.get('BETTER_AUTH_AUDIENCE', '')
# Documented Better Auth JWT-plugin default signing algorithm is EdDSA
# (Ed25519). Only this single algorithm is accepted; override only to match
# the provider's configured keyPairConfig.alg.
BETTER_AUTH_JWT_ALGORITHM = os.environ.get('BETTER_AUTH_JWT_ALGORITHM', 'EdDSA')
# Deprecated: the previous invented introspection endpoint is no longer used.
BETTER_AUTH_VERIFICATION_URL = os.environ.get('BETTER_AUTH_VERIFICATION_URL', '')


def _https_required(url):
    """Allow HTTPS anywhere; allow HTTP only for exact loopback hosts."""
    from urllib.parse import urlparse

    if not url:
        return False
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    scheme = (parsed.scheme or '').lower()
    host = (parsed.hostname or '').lower()
    if scheme == 'https':
        return bool(host)
    if scheme == 'http':
        return host in ('localhost', '127.0.0.1', '::1')
    return False


_JWKS_CLIENTS = {}


def _jwks_client():
    """Return a process-wide cached PyJWKClient for the configured JWKS URL.

    Caching matters: constructing a client per verification would refetch
    the JWKS document on every authenticated request.
    """
    import jwt as pyjwt

    url = BETTER_AUTH_JWKS_URL
    client = _JWKS_CLIENTS.get(url)
    if client is None:
        client = pyjwt.PyJWKClient(url, cache_keys=True, lifespan=3600, timeout=5)
        _JWKS_CLIENTS[url] = client
    return client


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
    signing_key = _jwks_client().get_signing_key_from_jwt(token)
    return pyjwt.decode(
        token,
        signing_key,
        algorithms=[BETTER_AUTH_JWT_ALGORITHM],
        issuer=BETTER_AUTH_ISSUER,
        audience=BETTER_AUTH_AUDIENCE,
        options={'require': ['exp', 'iss', 'aud', 'sub']},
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
            # Stable provider subject is mandatory (JWT sub; default = user id
            # per Better Auth JWT plugin getSubject). Never link by email alone
            # without checking the subject mapping.
            subject = str(claims.get('sub') or data.get('id') or data.get('sub') or '').strip()
            # Never link or provision an account from an unverified email.
            email = (data.get('email') or '').strip().lower()
            if not subject or not email or data.get('email_verified') is not True:
                current_app.logger.warning('Better Auth identity rejected: missing subject or unverified email')
                return None
            from .models import User
            from .extensions import db
            user = User.query.filter_by(external_subject=subject).first()
            if user:
                if user.email != email:
                    current_app.logger.warning('Better Auth subject/email mismatch')
                    return None
                return user
            by_email = User.query.filter_by(email=email).first()
            if by_email:
                if by_email.external_subject:
                    # A different provider account already owns this email.
                    current_app.logger.warning('Better Auth linking conflict: email bound to another subject')
                    return None
                # Pre-existing local (password) account with the same email:
                # do NOT silently link on email alone. Email match is not
                # proof the local account holder consents to the merge;
                # linking requires an explicit, authenticated process
                # (authenticated local user confirming the provider link,
                # or an owner/admin-approved merge) — not implemented here.
                current_app.logger.warning(
                    'Better Auth linking refused: pre-existing local account requires explicit linking process'
                )
                return None
            # Role/status are NEVER taken from the identity provider payload:
            # default to passenger; operator/admin require server-side approval.
            # Race‑safe provisioning: retry up to 3 times so a concurrent request
            # that commits first doesn't cause our commit to fail silently or raise.
            new_user = None
            for _try in range(3):
                # Double‑check before each attempt so we pick up any user another request just created.
                existing = User.query.filter_by(external_subject=subject).first()
                if existing:
                    if existing.email != email:
                        current_app.logger.warning(
                            'Better Auth linking refused: pre-existing local account '\
                            'requires explicit linking process'
                        )
                        return None
                    return existing

                new_user = User(
                    name=(data.get('name') or '').strip() or 'Passenger',
                    email=email,
                    external_subject=subject,
                    role='passenger',
                    status='active',
                    # Disabled hash: these accounts authenticate via Better Auth only.
                    password_hash=f"betterauth${secrets.token_urlsafe(32)}",
                    loyalty_points=0,
                )
                db.session.add(new_user)
                try:
                    db.session.commit()
                    return new_user
                except Exception as _e:
                    db.session.rollback()
                    # Unique‑constraint violation on external_subject or email means another
                    # request won the race — re‑query and return that user instead of raising.
                    import sqlite3 as _sqlite
                    if isinstance(_e, _sqlite.IntegrityError) and 'UNIQUE constraint failed' in str(_e):
                        continue
                    # Re‑raise unexpected errors (e.g. bad data, connection loss).
                    raise
            # Exhausted retries — treat as anonymous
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
    # a competing loader here. Bearer tokens are handled via request_loader
    # (NOT login_user): a short-lived JWT must not mint a long-lived Flask
    # session cookie that outlives the token. Flask-Login consults the
    # cookie session first, so cookie precedence is preserved.
    from .extensions import login_manager

    @login_manager.request_loader
    def _load_bearer_user(req):
        auth_header = req.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            return _get_better_auth_user(auth_header[7:])
        return None

    @app.before_request
    def better_auth_before_request():
        if flask_current_user.is_authenticated:
            g.user = flask_current_user._get_current_object()
            return
        from .better_auth import _AnonymousUserMixin
        g.user = _AnonymousUserMixin()

    app.jinja_env.globals['better_auth_verified'] = lambda: g.user.is_authenticated if hasattr(g, 'user') and g.user else False


def better_auth_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # current_user resolves cookie session first, then the Bearer
        # request_loader; no login_user call (no persistent cookie minted).
        if not flask_current_user.is_authenticated:
            from flask import make_response
            resp = make_response('Unauthorized', 401)
            resp.headers['WWW-Authenticate'] = 'Bearer'
            return resp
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
