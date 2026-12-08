import json
import os
import urllib.request
import urllib.request
from flask import current_app, g, request, abort
from flask_login import LoginManager, login_user, logout_user, current_user as flask_current_user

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
            from .models import User
            from .extensions import db
            user = db.session.get(User, result['user'].get('id'))
            if not user and result['user'].get('id'):
                data = result['user']
                user = User(
                    id=data['id'],
                    name=data.get('name', ''),
                    email=data.get('email', ''),
                    role=data.get('role', 'passenger'),
                    status=data.get('status', 'active'),
                    loyalty_points=data.get('loyalty_points', 0)
                )
                db.session.add(user)
                db.session.commit()
            return user
    except Exception as e:
        current_app.logger.error(f'Better Auth verification failed: {e}')
    return None


def init_better_auth_app(app):
    login_manager = LoginManager()
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        from .models import User
        from .extensions import db
        return db.session.get(User, int(user_id)) if user_id else None

    @app.before_request
    def better_auth_before_request():
        token = None
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            token = auth_header[7:]
        user = verify_better_auth_token(token) if token else None
        if user:
            login_user(user, request=request)
            g.user = user
        else:
            from flask_login import AnonymousUserMixin
            g.user = AnonymousUserMixin()
            if flask_current_user.is_authenticated:
                logout_user()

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