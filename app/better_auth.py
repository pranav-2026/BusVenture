import os
import secrets
from flask import current_app, g, request, abort
from flask_login import current_user as flask_current_user


def _is_unique_violation(exc):
    """True if a SQLAlchemy IntegrityError is a unique-constraint violation.

    Works across drivers: PostgreSQL via psycopg v3 reports SQLSTATE 23505
    (UniqueViolation); SQLite reports 'UNIQUE constraint failed'. SQLAlchemy
    wraps the DBAPI error as exc.orig, so inspect that, not str(exc) alone.
    """
    orig = getattr(exc, 'orig', exc)
    sqlstate = getattr(orig, 'sqlstate', None) or getattr(orig, 'pgcode', None)
    if sqlstate == '23505':
        return True
    if 'unique' in type(orig).__name__.lower():
        return True
    msg = str(orig).lower()
    return 'unique constraint failed' in msg or 'duplicate key' in msg or 'uniqueviolation' in msg


BETTER_AUTH_JWKS_URL = os.environ.get('BETTER_AUTH_JWKS_URL', '')
BETTER_AUTH_ISSUER = os.environ.get('BETTER_AUTH_ISSUER', '')
BETTER_AUTH_AUDIENCE = os.environ.get('BETTER_AUTH_AUDIENCE', '')
# Documented Better Auth JWT-plugin default signing algorithm is EdDSA
# (Ed25519). Only this single algorithm is accepted; override only to match
# the provider's configured keyPairConfig.alg.
BETTER_AUTH_JWT_ALGORITHM = os.environ.get('BETTER_AUTH_JWT_ALGORITHM', 'EdDSA')


def _ba_env(name, default=''):
    """Read Better Auth config at call time, not only at import.

    An explicitly present environment variable wins even when empty (so
    operators can deliberately clear a value); only when the variable is
    entirely absent does the module-level fallback (monkeypatched by tests)
    apply. Avoids import-time freezing when env is populated after import.
    """
    if name in os.environ:
        return os.environ[name]
    return globals().get(name, '') or default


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


import threading as _threading

_JWKS_CLIENTS = {}
_JWKS_LOCK = _threading.Lock()


def _jwks_client():
    """Return a process-wide cached PyJWKClient for the configured JWKS URL.

    Caching matters: constructing a client per verification would refetch
    the JWKS document on every authenticated request. Population is guarded
    by a lock (multi-threaded WSGI), and only the currently configured URL
    is retained so runtime URL changes cannot leak stale clients.
    """
    import jwt as pyjwt

    url = _ba_env('BETTER_AUTH_JWKS_URL')
    with _JWKS_LOCK:
        client = _JWKS_CLIENTS.get(url)
        if client is None:
            _JWKS_CLIENTS.clear()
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

    jwks_url = _ba_env('BETTER_AUTH_JWKS_URL')
    issuer = _ba_env('BETTER_AUTH_ISSUER')
    audience = _ba_env('BETTER_AUTH_AUDIENCE')
    algorithm = _ba_env('BETTER_AUTH_JWT_ALGORITHM', 'EdDSA')
    if not (jwks_url and issuer and audience):
        current_app.logger.error('Better Auth JWT verification not configured (JWKS URL/issuer/audience)')
        return None
    if not _https_required(jwks_url):
        current_app.logger.error('Better Auth JWKS URL must use HTTPS')
        return None
    signing_key = _jwks_client().get_signing_key_from_jwt(token)
    return pyjwt.decode(
        token,
        signing_key,
        algorithms=[algorithm],
        issuer=issuer,
        audience=audience,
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
                    # Verified email changed at the provider: adopt it only
                    # if no other account owns the new address.
                    owner = User.query.filter_by(email=email).first()
                    if owner is not None and owner.id != user.id:
                        current_app.logger.warning('Better Auth email change conflicts with existing account')
                        return None
                    old_email = user.email
                    user.email = email
                    try:
                        db.session.commit()
                        current_app.logger.info('Better Auth email updated for subject')
                    except Exception:
                        db.session.rollback()
                        current_app.logger.warning('Better Auth email update failed; keeping %s', old_email)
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
            # Race-safe provisioning: if a concurrent request commits the same
            # subject/email first, our commit raises a unique violation; roll
            # back, re-query by subject, and return that user only when both
            # subject and email match. Exhaustion fails closed (None).
            from sqlalchemy.exc import IntegrityError as _SAIntegrityError

            for _attempt in range(3):
                existing = User.query.filter_by(external_subject=subject).first()
                if existing:
                    if existing.email != email:
                        current_app.logger.warning('Better Auth subject/email mismatch')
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
                except _SAIntegrityError as e:
                    db.session.rollback()
                    if not _is_unique_violation(e):
                        raise
                    # Lost the race: re-query by subject and return only on
                    # an exact subject+email match.
                    winner = User.query.filter_by(external_subject=subject).first()
                    if winner is not None and winner.email == email:
                        return winner
                    if winner is not None:
                        current_app.logger.warning('Better Auth subject/email mismatch after race')
                        return None
                    # Winner may have been rolled back too; loop to retry.
                    continue
            current_app.logger.error('Better Auth provisioning exhausted retries; failing closed')
            return None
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
    from flask_login import AnonymousUserMixin

    class _SafeAnonymousUser(AnonymousUserMixin):
        """Flask-Login anonymous user with a safe id for templates.

        Registered through login_manager.anonymous_user (the configured
        mechanism) rather than ad-hoc objects assigned to g.user.
        """

        id = None

    login_manager.anonymous_user = _SafeAnonymousUser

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
        g.user = login_manager.anonymous_user()

    app.jinja_env.globals['better_auth_verified'] = lambda: flask_current_user.is_authenticated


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
                from flask import make_response
                resp = make_response('Authentication required', 401)
                resp.headers['WWW-Authenticate'] = 'Bearer'
                return resp
            if current.role not in allowed_roles:
                abort(403, f'Role required: {", ".join(allowed_roles)}')
            if current.role == 'operator' and current.status not in ('approved', 'active'):
                abort(403, 'Operator account must be approved')
            return f(*args, **kwargs)
        return decorated_function
    return decorator
