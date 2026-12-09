import json
import os
import secrets
import urllib.request
from flask import current_app, g, request, abort
from flask_login import login_user, current_user as flask_current_user

BETTER_AUTH_PUBLIC_KEY = os.environ.get('BETTER_AUTH_PUBLIC_KEY', '')
BETTER_AUTH_VERIFICATION_URL = os.environ.get('BETTER_AUTH_VERIFICATION_URL', '')
BETTER_AUTH_CLIENT_ID = os.environ.get('BETTER_AUTH_CLIENT_ID', '')


def verify_better_auth_token(token):
    if not token or not BETTER_AUTH_VERIFICATION_URL:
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
                db.session.commit()
            return user
    except Exception as e:
        current_app.logger.error(f'Better Auth verification failed: {e}')
    return None


def init_better_auth_app(app):
    # Reuse the application's existing LoginManager (see app/extensions.py) and
    # its user_loader registered in app/__init__.py. Creating a second manager
    # would leave two competing session loaders.
    from .extensions import login_manager

    @login_manager.user_loader
    def _load_user(user_id):
        from .models import User
        from .extensions import db
        try:
            return db.session.get(User, int(user_id)) if user_id else None
        except (TypeError, ValueError):
            return None

    @app.before_request
    def better_auth_before_request():
        token = None
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]
        elif flask_current_user.is_authenticated:
            # Preserve the existing cookie session; never force a logout.
            g.user = flask_current_user._get_current_object()
            return
        user = verify_better_auth_token(token) if token else None
        if user:
            login_user(user, request=request)
            g.user = user
        else:
            from flask_login import AnonymousUserMixin
            g.user = AnonymousUserMixin()

    app.jinja_env.globals['better_auth_verified'] = lambda: g.user.is_authenticated if hasattr(g, 'user') and g.user else False


def better_auth_required(f):
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        token = None
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]
        if token:
            user = verify_better_auth_token(token)
            if user:
                login_user(user, request=request)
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
