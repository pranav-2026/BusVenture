import os
import secrets
from flask import Flask, render_template, request
from .extensions import db, login_manager, csrf, migrate
from config import Config


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    migrate.init_app(app, db)
    from .better_auth import init_better_auth_app
    init_better_auth_app(app)

    from .models import User
    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(User, int(user_id))
        except (TypeError, ValueError):
            return None

    from .routes import main, auth, passenger, operator, admin
    from .features.landing import features
    from .stage8_routes import stage8
    from .admin_pro_routes import admin_pro
    app.register_blueprint(main)
    app.register_blueprint(features)
    app.register_blueprint(auth, url_prefix='/auth')
    app.register_blueprint(passenger, url_prefix='/passenger')
    app.register_blueprint(operator, url_prefix='/operator')
    app.register_blueprint(admin, url_prefix='/admin')
    app.register_blueprint(stage8)
    app.register_blueprint(admin_pro)

    @app.context_processor
    def inject_platform_settings():
        from .models import PlatformSetting
        try:
            values={x.key:x.value for x in PlatformSetting.query.all()}
        except Exception:
            db.session.rollback(); values={}
        palette={'red':'#c92335','blue':'#2463b5','violet':'#7651b5','green':'#16845d'}
        return {'platform_settings': values, 'platform_accent': palette.get(values.get('accent','red'),'#c92335')}

    @app.after_request
    def audit_successful_mutations(response):
        # Generic write-event coverage complements the detailed audit records in
        # sensitive workflows. Never store submitted form values or credentials.
        try:
            from flask_login import current_user
            from .models import AuditLog
            if request.method == 'POST' and response.status_code < 400 and current_user.is_authenticated:
                path=request.path
                if path.startswith('/admin/') or path.startswith('/auth/'):
                    category='security'
                elif path.startswith('/operator/') or path.startswith('/driver/'):
                    category='operator'
                elif path.startswith('/passenger/book') or path.startswith('/passenger/pay') or path.startswith('/passenger/booking'):
                    category='booking'
                else:
                    category='general'
                db.session.add(AuditLog(actor_id=current_user.id,action=('http_post:'+(request.endpoint or 'unknown'))[:120],
                    detail=f'{request.method} {path}'[:500],category=category,
                    ip_address=(request.remote_addr or '')[:64],
                    target_type=path.strip('/').split('/')[0][:40]))
                db.session.commit()
        except Exception:
            db.session.rollback()
            app.logger.exception('Could not write generic audit event')
        return response

    def upgrade_schema():
        # Small, additive SQLite/PostgreSQL-compatible schema upgrade. Never drops user data.
        from sqlalchemy import inspect, text
        inspector = inspect(db.engine)
        additions = {
            'user': {'external_subject': "VARCHAR(255)"},
            'bus': {
                'seat_layout': "VARCHAR(20) DEFAULT '2+2'",
                'make': "VARCHAR(80) DEFAULT ''", 'model': "VARCHAR(80) DEFAULT ''",
                'manufacturing_year': 'INTEGER', 'vehicle_status': "VARCHAR(24) DEFAULT 'active'",
                'insurance_expiry': 'DATE', 'fitness_expiry': 'DATE', 'permit_expiry': 'DATE', 'ladies_seats': "TEXT DEFAULT ''"
            },
            'trip': {'driver_id': 'INTEGER REFERENCES driver(id)'}, 
            'review': {
                'bus_rating': 'INTEGER', 'operator_rating': 'INTEGER',
                'ambience_rating': 'INTEGER', 'driver_rating': 'INTEGER',
                'cleanliness_rating': 'INTEGER', 'punctuality_rating': 'INTEGER'
            },
            'booking': {'return_trip_id': 'INTEGER REFERENCES trip(id)', 'return_seats': "VARCHAR(200) DEFAULT ''", 'loyalty_discount': 'FLOAT DEFAULT 0', 'payment_expires_at': 'DATETIME', 'add_ons': "TEXT DEFAULT ''"},
            'booked_seat': {'passenger_gender': "VARCHAR(12) DEFAULT 'unspecified'"},
            'commission_rule': {'operator_id': 'INTEGER REFERENCES user(id)', 'route_id': 'INTEGER REFERENCES bus_route(id)'},
            'audit_log': {'category': "VARCHAR(30) NOT NULL DEFAULT 'general'", 'ip_address': "VARCHAR(64) DEFAULT ''", 'target_type': "VARCHAR(40) DEFAULT ''", 'target_id': "VARCHAR(64) DEFAULT ''", 'before_value': "TEXT DEFAULT ''", 'after_value': "TEXT DEFAULT ''"},
        }
        for table, columns in additions.items():
            if table not in inspector.get_table_names():
                continue
            existing = {column['name'] for column in inspector.get_columns(table)}
            for name, definition in columns.items():
                if name not in existing:
                    # Quote the table identifier: "user" is a reserved word in
                    # PostgreSQL, so unquoted ALTER TABLE user would fail there.
                    db.session.execute(text(f'ALTER TABLE "{table}" ADD COLUMN {name} {definition}'))

        # Older SQLite databases may predate the SeatHold table-level unique
        # constraint. Remove expired rows and resolve any legacy duplicate rows
        # deterministically, then install a unique index without dropping data
        # from any other table. The route also checks active holds explicitly.
        if 'seat_hold' in inspector.get_table_names():
            db.session.execute(text('DELETE FROM seat_hold WHERE expires_at <= CURRENT_TIMESTAMP'))
            db.session.execute(text(
                'DELETE FROM seat_hold WHERE id NOT IN '
                '(SELECT MIN(id) FROM seat_hold GROUP BY trip_id, seat_no)'
            ))
            db.session.execute(text(
                'CREATE UNIQUE INDEX IF NOT EXISTS uq_seat_hold_trip_seat_idx '
                'ON seat_hold (trip_id, seat_no)'
            ))
        if 'audit_log' in inspector.get_table_names():
            db.session.execute(text('CREATE INDEX IF NOT EXISTS ix_audit_log_category_created ON audit_log (category, created_at)'))
        if 'commission_rule' in inspector.get_table_names():
            db.session.execute(text('CREATE INDEX IF NOT EXISTS ix_commission_rule_operator_route_active ON commission_rule (operator_id, route_id, active)'))
        # Database-level uniqueness for the Better Auth subject mapping on
        # existing databases (fresh installs get it from the model). NULLs
        # (local-only accounts) remain allowed; IF NOT EXISTS keeps this
        # safe to run repeatedly on both SQLite and PostgreSQL.
        tables_now = inspect(db.engine).get_table_names()
        if 'user' in tables_now:
            cols_now = {c['name'] for c in inspect(db.engine).get_columns('user')}
            if 'external_subject' in cols_now:
                db.session.execute(text(
                    'CREATE UNIQUE INDEX IF NOT EXISTS uq_user_external_subject '
                    'ON "user" (external_subject)'
                ))
            if 'phone' in cols_now:
                # Existing databases may already hold duplicate phone
                # values (phone was a plain index before), which would
                # abort CREATE UNIQUE INDEX. Mirror the seat_hold
                # cleanup above: report the duplicates and keep the
                # phone only on the earliest account per number,
                # clearing it (phoneless) on later duplicates instead
                # of deleting user accounts.
                duplicates = db.session.execute(text(
                    'SELECT phone, COUNT(*) AS n FROM "user" '
                    "WHERE phone IS NOT NULL AND phone <> '' "
                    'GROUP BY phone HAVING COUNT(*) > 1'
                )).all()
                if duplicates:
                    extra = sum(row[1] - 1 for row in duplicates)
                    app.logger.warning(
                        'Found %s duplicate phone value(s) affecting %s account(s); '
                        "keeping phone on the earliest account per number and clearing it on later duplicates",
                        len(duplicates), extra,
                    )
                    db.session.execute(text(
                        "UPDATE \"user\" SET phone = '' "
                        "WHERE phone IS NOT NULL AND phone <> '' AND id NOT IN "
                        "(SELECT MIN(id) FROM \"user\" "
                        "WHERE phone IS NOT NULL AND phone <> '' GROUP BY phone)"
                    ))
                # Fresh installs get the partial index from the model. On
                # PostgreSQL, drop the old full-table phone unique
                # constraint (if a database has it) so phoneless rows ('')
                # are not rejected, then install the partial index. The
                # index creation runs in a savepoint so any failure
                # cannot roll back the rest of the upgrade.
                if db.engine.dialect.name == 'postgresql':
                    with db.session.begin_nested():
                        db.session.execute(text('ALTER TABLE "user" DROP CONSTRAINT IF EXISTS uq_user_phone'))
                try:
                    with db.session.begin_nested():
                        db.session.execute(text(
                            "CREATE UNIQUE INDEX IF NOT EXISTS uq_user_phone "
                            "ON \"user\" (phone) WHERE phone <> ''"
                        ))
                except Exception:
                    app.logger.exception('Could not create uq_user_phone index; continuing schema upgrade')
        if 'rate_limit' in tables_now and db.engine.dialect.name == 'postgresql':
            with db.session.begin_nested():
                db.session.execute(text('ALTER TABLE rate_limit ALTER COLUMN key TYPE VARCHAR(255)'))
        db.session.commit()

    @app.cli.command('init-db')
    def init_db():
        db.create_all()
        upgrade_schema()
        print('Database tables created/upgraded. Existing tables and data were preserved.')

    @app.cli.command('upgrade-schema')
    def upgrade_schema_command():
        db.create_all()
        upgrade_schema()
        print('Additive schema upgrade completed. Existing records were preserved.')

    @app.cli.command('create-admin')
    def create_admin():
        import getpass
        from .models import User
        email = input('Admin email: ').strip().lower()
        name = input('Admin name: ').strip() or 'Administrator'
        password = getpass.getpass('Admin password (12+ characters): ')
        if len(password) < 12:
            print('Password must be at least 12 characters.'); return
        if User.query.filter_by(email=email).first():
            print('An account with that email already exists.'); return
        user = User(name=name, email=email, role='admin', status='active')
        user.set_password(password)
        db.session.add(user); db.session.commit()
        print('Administrator created.')

    @app.cli.command('seed-demo')
    def seed_demo():
        from datetime import datetime, timedelta
        from .models import User, Bus, BusRoute, Trip, Coupon
        op = User.query.filter_by(email='demo.operator@busventure.local').first()
        if not op:
            op = User(name='Demo Travels', email='demo.operator@busventure.local', role='operator', status='approved')
            demo_password = secrets.token_urlsafe(18)
            op.set_password(demo_password); db.session.add(op); db.session.flush()
        bus = Bus.query.filter_by(number='TN01BV0001').first()
        if not bus:
            bus = Bus(operator_id=op.id, name='BusVenture Express', number='TN01BV0001', bus_type='AC Seater', amenities='Wi-Fi, Charging point, Water', seats=36)
            db.session.add(bus); db.session.flush()
        route = BusRoute.query.filter_by(operator_id=op.id, source='Salem', destination='Chennai').first()
        if not route:
            route = BusRoute(operator_id=op.id, source='Salem', destination='Chennai', distance_km=340, boarding_point='Salem New Bus Stand', dropping_point='Koyambedu')
            db.session.add(route); db.session.flush()
        if not Trip.query.filter_by(bus_id=bus.id, route_id=route.id).first():
            departure = (datetime.now() + timedelta(days=1)).replace(hour=21, minute=0, second=0, microsecond=0)
            db.session.add(Trip(bus_id=bus.id, route_id=route.id, departure=departure, arrival=departure+timedelta(hours=6), fare=650))
        if not Coupon.query.filter_by(code='WELCOME10').first():
            db.session.add(Coupon(code='WELCOME10', kind='percent', value=10, min_amount=300, max_discount=150, usage_limit=500, per_user_limit=1))
        db.session.commit()
        if 'demo_password' in locals():
            print('Demo data ready. New demo operator credentials (shown once):')
            print('Email: demo.operator@busventure.local')
            print(f'Password: {demo_password}')
        else:
            print('Demo data ready. Existing demo operator was left unchanged; its password was not displayed.')

    @app.errorhandler(404)
    def not_found(_): return render_template('error.html', code=404, message='The page you requested was not found.'), 404
    @app.errorhandler(403)
    def forbidden(_): return render_template('error.html', code=403, message='You do not have permission to view this page.'), 403
    @app.errorhandler(500)
    def server_error(_):
        db.session.rollback()
        return render_template('error.html', code=500, message='Something went wrong. Please try again.'), 500
    return app
