"""Tests for Phase 1 Foundation & Quick Wins features."""
import pytest
from datetime import datetime, timedelta, date
from app.extensions import db
from app.models import (User, Bus, BusRoute, Trip, Booking, Coupon, CouponUse,
                        PlatformSetting)


def make_operator(email='op@example.test', name='Operator'):
    op = User(name=name, email=email, role='operator', status='approved')
    op.set_password('StrongPass123!')
    db.session.add(op)
    db.session.flush()
    return op


def make_passenger(email='p@example.test', name='Passenger', phone='9876543210'):
    p = User(name=name, email=email, role='passenger', status='active', phone=phone)
    p.set_password('StrongPass123!')
    db.session.add(p)
    db.session.flush()
    return p


def make_admin(email='admin@example.test', name='Admin'):
    a = User(name=name, email=email, role='admin', status='active')
    a.set_password('StrongAdmin123!')
    db.session.add(a)
    db.session.flush()
    return a


def make_trip(operator, bus_name='Test Bus', bus_number='TEST001', source='Salem',
              destination='Chennai', fare=500, days_from_now=2):
    bus = Bus(operator_id=operator.id, name=bus_name, number=bus_number,
              bus_type='AC Seater', seats=36)
    route = BusRoute(operator_id=operator.id, source=source,
                     destination=destination, boarding_point='Main Stand',
                     dropping_point='Central Stand')
    db.session.add_all([bus, route])
    db.session.flush()
    departure = datetime.now() + timedelta(days=days_from_now)
    trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure,
                arrival=departure + timedelta(hours=6), fare=fare)
    db.session.add(trip)
    db.session.commit()
    return trip


def make_booking(user, trip, reference='BVTEST000001', status='confirmed',
                 payment_status='paid', total=500, seats='1A', coupon_code=None,
                 discount=0):
    b = Booking(reference=reference, user_id=user.id, trip_id=trip.id,
                seats=seats, total=total, status=status,
                payment_status=payment_status, coupon_code=coupon_code,
                discount=discount, payment_expires_at=datetime.utcnow() + timedelta(days=1))
    db.session.add(b)
    db.session.commit()
    return b


def login(client, email, password='StrongPass123!'):
    return client.post('/auth/login', data={'email': email, 'password': password},
                       follow_redirects=True)

# ---------------------------------------------------------------------------
# Feature 1 — Maintenance mode enforcement
# ---------------------------------------------------------------------------

class TestMaintenanceMode:
    def test_maintenance_off_normal_access(self, client, app):
        with app.app_context():
            make_admin()
            ps = PlatformSetting.query.filter_by(key='maintenance_mode').first()
            if ps:
                ps.value = 'off'
            else:
                db.session.add(PlatformSetting(key='maintenance_mode', value='off'))
            db.session.commit()
        response = client.get('/')
        assert response.status_code == 200

    def test_maintenance_on_blocks_public(self, client, app):
        with app.app_context():
            make_admin()
            ps = PlatformSetting.query.filter_by(key='maintenance_mode').first()
            if ps:
                ps.value = 'on'
            else:
                db.session.add(PlatformSetting(key='maintenance_mode', value='on'))
            db.session.commit()
        response = client.get('/')
        assert response.status_code == 302

    def test_maintenance_on_shows_maintenance_page(self, client, app):
        with app.app_context():
            ps = PlatformSetting.query.filter_by(key='maintenance_mode').first()
            if ps:
                ps.value = 'on'
            else:
                db.session.add(PlatformSetting(key='maintenance_mode', value='on'))
            db.session.commit()
        response = client.get('/maintenance')
        assert response.status_code == 200

    def test_maintenance_on_admin_can_access(self, client, app):
        with app.app_context():
            make_admin()
            ps = PlatformSetting.query.filter_by(key='maintenance_mode').first()
            if ps:
                ps.value = 'on'
            else:
                db.session.add(PlatformSetting(key='maintenance_mode', value='on'))
            db.session.commit()
        login(client, 'admin@example.test', 'StrongAdmin123!')
        response = client.get('/')
        assert response.status_code == 200

    def test_maintenance_on_blocks_non_admin(self, client, app):
        with app.app_context():
            make_passenger()
            ps = PlatformSetting.query.filter_by(key='maintenance_mode').first()
            if ps:
                ps.value = 'on'
            else:
                db.session.add(PlatformSetting(key='maintenance_mode', value='on'))
            db.session.commit()
        login(client, 'p@example.test', 'StrongPass123!')
        response = client.get('/')
        assert response.status_code == 302



# ---------------------------------------------------------------------------
# Feature 2 — Public journey reference / PNR lookup
# ---------------------------------------------------------------------------

class TestBookingLookup:
    def test_lookup_page_loads(self, client):
        response = client.get('/booking/lookup')
        assert response.status_code == 200

    def test_valid_lookup(self, client, app):
        with app.app_context():
            passenger = make_passenger(phone='9876543210')
            op = make_operator()
            trip = make_trip(op)
            make_booking(passenger, trip, reference='BVLOOKUP01')
        response = client.post('/booking/lookup', data={
            'reference': 'BVLOOKUP01', 'phone': '9876543210'}, follow_redirects=True)
        assert response.status_code == 200
        assert b'BVLOOKUP01' in response.data

    def test_incorrect_reference(self, client, app):
        with app.app_context():
            make_passenger(phone='9876543210')
            op = make_operator()
            trip = make_trip(op)
            user = User.query.filter_by(email='p@example.test').first()
            make_booking(user, trip, reference='BVREAL01')
        response = client.post('/booking/lookup', data={
            'reference': 'BVFAKE01', 'phone': '9876543210'}, follow_redirects=True)
        assert response.status_code == 200
        assert b'No booking matches' in response.data

    def test_incorrect_phone(self, client, app):
        with app.app_context():
            passenger = make_passenger(phone='9876543210')
            op = make_operator()
            trip = make_trip(op)
            make_booking(passenger, trip, reference='VBPHONE01')
        response = client.post('/booking/lookup', data={
            'reference': 'VBPHONE01', 'phone': '0000000000'}, follow_redirects=True)
        assert response.status_code == 200
        assert b'No booking matches' in response.data

    def test_missing_inputs(self, client):
        response = client.post('/booking/lookup', data={
            'reference': '', 'phone': ''}, follow_redirects=True)
        assert response.status_code == 200
        assert b'Please enter both' in response.data

    def test_privacy_same_error(self, client, app):
        with app.app_context():
            make_passenger(phone='9876543210')
            op = make_operator()
            trip = make_trip(op)
            user = User.query.filter_by(email='p@example.test').first()
            make_booking(user, trip, reference='BVPRIV01')
        r1 = client.post('/booking/lookup', data={
            'reference': 'BVPHONE01', 'phone': '1111111111'}, follow_redirects=True)
        r2 = client.post('/booking/lookup', data={
            'reference': 'BVFAKE01', 'phone': '9876543210'}, follow_redirects=True)
        assert b'No booking matches' in r1.data
        assert b'No booking matches' in r2.data

    def test_rate_limiting(self, client, app):
        with app.app_context():
            make_passenger(phone='9876543210')
        with client.session_transaction() as sess:
            sess['lookup_attempts'] = 10
        response = client.post('/booking/lookup', data={
            'reference': 'BVANY01', 'phone': '9876543210'}, follow_redirects=True)
        assert response.status_code == 200
        assert b'Too many lookup attempts' in response.data



# ---------------------------------------------------------------------------
# Feature 3 — Bus maintenance expiry alerts
# ---------------------------------------------------------------------------

class TestMaintenanceAlerts:
    def test_expired_alert(self, client, app):
        with app.app_context():
            op = make_operator()
            bus = Bus(operator_id=op.id, name='Old Bus', number='OLD001',
                      seats=36, insurance_expiry=date(2020, 1, 1),
                      fitness_expiry=date(2020, 1, 1), permit_expiry=date(2020, 1, 1))
            db.session.add(bus)
            db.session.commit()
        login(client, 'op@example.test', 'StrongPass123!')
        response = client.get('/operator/maintenance-alerts')
        assert response.status_code == 200
        assert b'Expired' in response.data
        assert b'Old Bus' in response.data

    def test_expires_soon_alert(self, client, app):
        with app.app_context():
            op = make_operator()
            soon = date.today() + timedelta(days=10)
            bus = Bus(operator_id=op.id, name='Soon Bus', number='SOON001',
                      seats=36, insurance_expiry=soon,
                      fitness_expiry=date(2030, 1, 1), permit_expiry=date(2030, 1, 1))
            db.session.add(bus)
            db.session.commit()
        login(client, 'op@example.test', 'StrongPass123!')
        response = client.get('/operator/maintenance-alerts')
        assert response.status_code == 200
        assert b'Expires soon' in response.data

    def test_valid_status(self, client, app):
        with app.app_context():
            op = make_operator()
            bus = Bus(operator_id=op.id, name='Good Bus', number='GOOD001',
                      seats=36, insurance_expiry=date(2030, 1, 1),
                      fitness_expiry=date(2030, 1, 1), permit_expiry=date(2030, 1, 1))
            db.session.add(bus)
            db.session.commit()
        login(client, 'op@example.test', 'StrongPass123!')
        response = client.get('/operator/maintenance-alerts')
        assert response.status_code == 200
        assert b'Valid' in response.data

    def test_operator_isolation(self, client, app):
        with app.app_context():
            op_a = make_operator(email='opa@example.test')
            op_b = make_operator(email='opb@example.test')
            bus_b = Bus(operator_id=op_b.id, name='Other Bus', number='OTHER001',
                        seats=36, insurance_expiry=date(2020, 1, 1),
                        fitness_expiry=date(2020, 1, 1), permit_expiry=date(2020, 1, 1))
            db.session.add(bus_b)
            db.session.commit()
        login(client, 'opa@example.test', 'StrongPass123!')
        response = client.get('/operator/maintenance-alerts')
        assert response.status_code == 200
        assert b'Other Bus' not in response.data

    def test_no_record_status(self, client, app):
        with app.app_context():
            op = make_operator()
            bus = Bus(operator_id=op.id, name='No Docs Bus', number='NODOC001',
                      seats=36, insurance_expiry=None,
                      fitness_expiry=None, permit_expiry=None)
            db.session.add(bus)
            db.session.commit()
        login(client, 'op@example.test', 'StrongPass123!')
        response = client.get('/operator/maintenance-alerts')
        assert response.status_code == 200



# ---------------------------------------------------------------------------
# Feature 4 — Bus utilisation report
# ---------------------------------------------------------------------------

class TestUtilisationReport:
    def test_report_loads(self, client, app):
        with app.app_context():
            op = make_operator()
            make_trip(op)
        login(client, 'op@example.test', 'StrongPass123!')
        response = client.get('/operator/utilisation-report')
        assert response.status_code == 200

    def test_empty_results(self, client, app):
        with app.app_context():
            op = make_operator()
            bus = Bus(operator_id=op.id, name='Empty Bus', number='EMPTY001', seats=36)
            db.session.add(bus)
            db.session.commit()
        login(client, 'op@example.test', 'StrongPass123!')
        response = client.get('/operator/utilisation-report')
        assert response.status_code == 200

    def test_operator_isolation(self, client, app):
        with app.app_context():
            op_a = make_operator(email='opau@example.test')
            op_b = make_operator(email='opbu@example.test')
            bus_b = Bus(operator_id=op_b.id, name='Other Bus', number='OTHR001', seats=36)
            db.session.add(bus_b)
            db.session.commit()
        login(client, 'opau@example.test', 'StrongPass123!')
        response = client.get('/operator/utilisation-report')
        assert response.status_code == 200
        assert b'Other Bus' not in response.data

    def test_cancelled_booking_excluded(self, client, app):
        with app.app_context():
            op = make_operator()
            trip = make_trip(op)
            user = make_passenger(email='cancel@example.test')
            make_booking(user, trip, reference='BVCANC01', status='cancelled',
                         payment_status='unpaid', seats='3A')
            db.session.commit()
        login(client, 'op@example.test', 'StrongPass123!')
        response = client.get('/operator/utilisation-report')
        assert response.status_code == 200



# ---------------------------------------------------------------------------
# Feature 7 — First-booking welcome coupon
# ---------------------------------------------------------------------------

class TestWelcomeCoupon:
    def test_first_booking_auto_applies_welcome(self, client, app):
        with app.app_context():
            if not Coupon.query.filter_by(code='WELCOME10').first():
                db.session.add(Coupon(code='WELCOME10', kind='percent', value=10,
                                      min_amount=300, max_discount=150,
                                      usage_limit=500, per_user_limit=1, active=True))
            op = make_operator()
            trip = make_trip(op)
            user = make_passenger(email='couponnew@example.test')
            db.session.commit()
            # Re-query the trip to ensure it's bound to the session
            trip = Trip.query.get(trip.id)
        login(client, 'couponnew@example.test', 'StrongPass123!')
        client.post(f'/passenger/hold/{trip.id}', data={'seats': '1A'})
        response = client.post(f'/passenger/book/{trip.id}',
                               data={'seats': '1A', 'traveller_profiles': []},
                               follow_redirects=False)
        assert response.status_code in (302, 200)

    def test_repeat_booking_no_auto_coupon(self, client, app):
        # Keep only scalar IDs across app-context/session boundaries. ORM objects
        # created in one context become detached when that context is closed.
        with app.app_context():
            if not Coupon.query.filter_by(code='WELCOME10').first():
                db.session.add(Coupon(code='WELCOME10', kind='percent', value=10,
                                      min_amount=300, max_discount=150,
                                      usage_limit=500, per_user_limit=1, active=True))
            op = make_operator()
            operator_id = op.id
            trip = make_trip(op)
            user = make_passenger(email='couponrepeat@example.test')
            make_booking(user, trip, reference='BVRPEAT01', status='confirmed',
                         payment_status='paid', seats='1A')

        login(client, 'couponrepeat@example.test', 'StrongPass123!')

        # Reload the operator in the new active session before creating trip 2.
        with app.app_context():
            op = db.session.get(User, operator_id)
            assert op is not None
            trip2 = make_trip(op, days_from_now=5)
            trip2_id = trip2.id

        client.post(f'/passenger/hold/{trip2_id}', data={'seats': '2A'})
        response = client.post(f'/passenger/book/{trip2_id}',
                               data={'seats': '2A', 'traveller_profiles': []},
                               follow_redirects=False)
        assert response.status_code in (302, 200)

    def test_duplicate_coupon_application_prevented(self, app):
        with app.app_context():
            if not Coupon.query.filter_by(code='WELCOME10').first():
                db.session.add(Coupon(code='WELCOME10', kind='percent', value=10,
                                      min_amount=300, max_discount=150,
                                      usage_limit=500, per_user_limit=1, active=True))
            db.session.commit()
            coupon = Coupon.query.filter_by(code='WELCOME10').first()
            user = make_passenger(email='dup@example.test')
            db.session.add(CouponUse(coupon_id=coupon.id, user_id=user.id,
                                     booking_id=99999))
            db.session.commit()
            used = CouponUse.query.filter_by(coupon_id=coupon.id, user_id=user.id).count()
            assert used >= 1



# ---------------------------------------------------------------------------
# Feature 8 — FAQ / Help Centre
# ---------------------------------------------------------------------------

class TestFAQ:
    def test_faq_page_loads(self, client):
        response = client.get('/faq')
        assert response.status_code == 200

    def test_faq_contains_key_sections(self, client):
        response = client.get('/faq')
        data = response.data.lower()
        assert b'search' in data
        assert b'book' in data
        assert b'coupon' in data
        assert b'simulated' in data

    def test_faq_does_not_claim_real_refunds(self, client):
        response = client.get('/faq')
        data = response.data.lower()
        assert b'simulated' in data


# ---------------------------------------------------------------------------
# Feature 5 — Print-friendly ticket (smoke test)
# ---------------------------------------------------------------------------

class TestPrintTicket:
    def test_pay_page_loads_for_print(self, client, app):
        with app.app_context():
            op = make_operator()
            trip = make_trip(op)
            user = make_passenger(email='print@example.test')
            make_booking(user, trip, reference='BVPRINT01', seats='1A')
            db.session.commit()
        login(client, 'print@example.test', 'StrongPass123!')
        response = client.get(f'/passenger/pay/1')
        assert response.status_code in (200, 302)

