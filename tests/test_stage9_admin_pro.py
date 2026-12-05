from datetime import datetime, timedelta
from app.extensions import db
from app.models import User, Bus, BusRoute, Trip, Booking, PlatformSetting, AuditLog


def make_admin():
    user=User(name='Admin Pro',email='adminpro@example.test',role='admin',status='active')
    user.set_password('StrongAdmin123!')
    db.session.add(user); db.session.commit()
    return user


def test_admin_dashboard_has_admin_pro_sidebar(client, app):
    with app.app_context():
        make_admin()
    client.post('/auth/login',data={'email':'adminpro@example.test','password':'StrongAdmin123!'})
    response=client.get('/admin/dashboard')
    assert response.status_code==200
    assert b'Operators management' in response.data
    assert b'Security logs' in response.data
    assert b'Commission earned' in response.data


def test_admin_analytics_sections_are_separately_accessible(client, app):
    with app.app_context(): make_admin()
    client.post('/auth/login',data={'email':'adminpro@example.test','password':'StrongAdmin123!'})
    for section in ('overview','revenue','bookings','operators','routes','fleet','expenses','commissions','refunds','reviews'):
        response=client.get(f'/admin/analytics/{section}')
        assert response.status_code==200, section


def test_admin_can_save_platform_settings(client, app):
    with app.app_context(): make_admin()
    client.post('/auth/login',data={'email':'adminpro@example.test','password':'StrongAdmin123!'})
    response=client.post('/admin/settings',data={'website_name':'BusVenture Pro','accent':'blue','operator_registration':'off','passenger_booking':'on','maintenance_mode':'off'},follow_redirects=True)
    assert response.status_code==200
    with app.app_context():
        assert PlatformSetting.query.filter_by(key='website_name',value='BusVenture Pro').first()
        assert AuditLog.query.filter_by(action='platform_setting_changed',category='security').count()>=5


def test_operator_dashboard_trip_booking_count_and_driver_link(client, app):
    with app.app_context():
        op=User(name='Operator',email='operator9@example.test',role='operator',status='approved'); op.set_password('StrongOperator123!')
        passenger=User(name='Passenger',email='passenger9@example.test',role='passenger'); passenger.set_password('StrongPassenger123!')
        db.session.add_all([op,passenger]); db.session.flush()
        bus=Bus(operator_id=op.id,name='Express',number='TN09TEST',seats=36)
        route=BusRoute(operator_id=op.id,source='Salem',destination='Chennai')
        db.session.add_all([bus,route]); db.session.flush()
        departure=datetime.now()+timedelta(days=1)
        trip=Trip(bus_id=bus.id,route_id=route.id,departure=departure,arrival=departure+timedelta(hours=5),fare=500)
        db.session.add(trip); db.session.flush()
        db.session.add(Booking(reference='BVSTAGE9TEST1',user_id=passenger.id,trip_id=trip.id,seats='1A',total=500))
        db.session.commit(); trip_id=trip.id; op_id=op.id
    client.post('/auth/login',data={'email':'operator9@example.test','password':'StrongOperator123!'})
    response=client.get(f'/operator/dashboard?trip_id={trip_id}')
    assert response.status_code==200
    assert b'Manage drivers' in response.data
    assert b'Total bookings for this trip' in response.data
    assert b'>1<' in response.data


def test_security_and_booking_log_pages_are_protected(client, app):
    response=client.get('/admin/logs/security')
    assert response.status_code in (302,401)
    with app.app_context(): make_admin()
    client.post('/auth/login',data={'email':'adminpro@example.test','password':'StrongAdmin123!'})
    assert client.get('/admin/logs/security').status_code==200
    assert client.get('/admin/logs/booking').status_code==200
    assert client.get('/admin/logs/operator').status_code==200
    assert client.get('/admin/logs/export/all.csv').status_code==200
