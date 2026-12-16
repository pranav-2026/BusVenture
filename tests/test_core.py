import pytest
from datetime import datetime, timedelta
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import User, Bus, BusRoute, Trip, Booking, BookedSeat


def make_trip():
    operator = User(name='Operator', email='op@example.test', role='operator', status='approved')
    operator.set_password('StrongPass123!')
    db.session.add(operator); db.session.flush()
    bus = Bus(operator_id=operator.id, name='Test Express', number='TEST001', bus_type='AC Seater', seats=36)
    route = BusRoute(operator_id=operator.id, source='Salem', destination='Chennai')
    db.session.add_all([bus, route]); db.session.flush()
    departure = datetime.now() + timedelta(days=2)
    trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure, arrival=departure+timedelta(hours=6), fare=500)
    db.session.add(trip); db.session.commit()
    return trip


def test_homepage_loads(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'BusVenture' in response.data


def test_passenger_registration(client):
    response = client.post('/auth/register', data={'name':'Passenger','email':'p@example.test','password':'StrongPass123!','role':'passenger'}, follow_redirects=True)
    assert response.status_code == 200
    assert User.query.filter_by(email='p@example.test').first() is not None


def test_search_uses_trip_records(client, app):
    with app.app_context():
        make_trip()
    response = client.get('/search?from=Salem&to=Chennai')
    assert response.status_code == 200
    assert b'Test Express' in response.data


def test_duplicate_trip_seat_is_rejected(app):
    with app.app_context():
        trip = make_trip()
        user = User(name='Passenger', email='p@example.test', role='passenger'); user.set_password('StrongPass123!')
        db.session.add(user); db.session.flush()
        b1 = Booking(reference='BVTEST000001', user_id=user.id, trip_id=trip.id, seats='1A', total=500)
        db.session.add(b1); db.session.flush()
        db.session.add(BookedSeat(trip_id=trip.id, seat_no='1A', booking_id=b1.id)); db.session.commit()
        b2 = Booking(reference='BVTEST000002', user_id=user.id, trip_id=trip.id, seats='1A', total=500)
        db.session.add(b2); db.session.flush()
        db.session.add(BookedSeat(trip_id=trip.id, seat_no='1A', booking_id=b2.id))
        try:
            db.session.commit()
            assert False, 'Duplicate seat should fail the unique constraint'
        except IntegrityError:
            db.session.rollback()


def test_login_page_loads(client):
    assert client.get('/auth/login').status_code == 200


def login_passenger(client, email='p@example.test'):
    client.post('/auth/register', data={'name':'Passenger','email':email,'password':'StrongPass123!','role':'passenger'})


def test_passenger_can_mark_all_own_notifications_read(app, client):
    from app.models import Notification
    login_passenger(client, 'notify@example.test')
    with app.app_context():
        user=User.query.filter_by(email='notify@example.test').first()
        db.session.add_all([
            Notification(user_id=user.id,title='One',message='First'),
            Notification(user_id=user.id,title='Two',message='Second'),
        ])
        user_id=user.id
        db.session.commit()
    response=client.post('/passenger/notifications/read-all',follow_redirects=True)
    assert response.status_code==200
    with app.app_context():
        assert Notification.query.filter_by(user_id=user_id,read=False).count()==0


def test_seat_hold_is_created_and_expires(app, client):
    with app.app_context():
        trip=make_trip()
        trip_id=trip.id
    login_passenger(client)
    response=client.post(f'/passenger/hold/{trip_id}', data={'seats':'1A'})
    assert response.status_code == 200
    assert response.json['ok'] is True
    with app.app_context():
        from app.models import SeatHold
        hold=SeatHold.query.filter_by(trip_id=trip_id,seat_no='1A').first()
        assert hold is not None
        assert hold.expires_at > datetime.utcnow()


def test_return_trip_booking_requires_both_seat_holds(app, client):
    with app.app_context():
        outbound=make_trip()
        operator=User.query.filter_by(email='op@example.test').first()
        bus=Bus.query.filter_by(operator_id=operator.id).first()
        route=BusRoute(operator_id=operator.id,source='Chennai',destination='Salem')
        db.session.add(route); db.session.flush()
        inbound=Trip(bus_id=bus.id,route_id=route.id,departure=outbound.departure+timedelta(days=2),arrival=outbound.departure+timedelta(days=2,hours=6),fare=450)
        db.session.add(inbound); db.session.commit()
        out_id, in_id=outbound.id,inbound.id
    login_passenger(client)
    for trip_id in (out_id,in_id):
        r=client.post(f'/passenger/hold/{trip_id}',data={'seats':'1A'})
        assert r.status_code==200 and r.json['ok']
    response=client.post(f'/passenger/book/{out_id}',data={'return_trip':str(in_id),'seats':'1A','return_seats':'1A','seat_gender':'unspecified'},follow_redirects=False)
    assert response.status_code==302
    with app.app_context():
        booking=Booking.query.order_by(Booking.id.desc()).first()
        assert booking.return_trip_id==in_id
        assert booking.return_seats=='1A'
        assert BookedSeat.query.filter_by(trip_id=in_id,seat_no='1A').count()==1


def test_operator_cannot_edit_another_operators_bus(app, client):
    with app.app_context():
        make_trip()
        other=User(name='Other Operator',email='other@example.test',role='operator',status='approved')
        other.set_password('StrongPass123!'); db.session.add(other); db.session.flush()
        foreign_bus=Bus(operator_id=other.id,name='Other Bus',number='OTHER1',seats=36)
        db.session.add(foreign_bus); db.session.commit(); bus_id=foreign_bus.id
    with app.app_context():
        op=User.query.filter_by(email='op@example.test').first()
        op.status='approved'; db.session.commit()
    client.post('/auth/login',data={'email':'op@example.test','password':'StrongPass123!'})
    assert client.get(f'/operator/bus/{bus_id}/edit').status_code==404


def test_ticket_and_reports_routes_are_protected(client):
    assert client.get('/admin/reports.csv').status_code in (302,401)
    assert client.get('/operator/reports.csv').status_code in (302,401)


def test_second_passenger_cannot_hold_same_seat(app):
    # The app fixture keeps one application context alive for the whole test.
    # Flask-Login caches current_user on flask.g (application-context scoped),
    # so clear that cache before every request to emulate production's fresh
    # application context per request when using multiple test clients.
    from flask import g
    @app.before_request
    def clear_cached_login_user():
        g.pop('_login_user', None)
    with app.app_context():
        trip=make_trip(); trip_id=trip.id
    c1=app.test_client(); c2=app.test_client()
    login_passenger(c1,'one@example.test'); login_passenger(c2,'two@example.test')
    # Re-authenticate each independent browser after both accounts exist. This
    # avoids relying on the registration flow's implicit login in a multi-client
    # test and verifies that each hold request uses its own authenticated session.
    for browser, email in ((c1, 'one@example.test'), (c2, 'two@example.test')):
        login_response = browser.post('/auth/login', data={
            'email': email, 'password': 'StrongPass123!'
        })
        assert login_response.status_code == 302
    with app.app_context():
        first_user_id=User.query.filter_by(email='one@example.test').one().id
        second_user_id=User.query.filter_by(email='two@example.test').one().id
        assert first_user_id != second_user_id, 'The two test clients must represent different passengers.'
    # Inspect each browser cookie in its own request context. Do not nest
    # session_transaction contexts for separate clients in one with statement.
    with c1.session_transaction() as first_session:
        assert first_session.get('_user_id') == str(first_user_id)
    with c2.session_transaction() as second_session:
        assert second_session.get('_user_id') == str(second_user_id)
    # Confirm each signed cookie resolves to the expected account on a request.
    first_profile = c1.get('/passenger/profile')
    assert first_profile.status_code == 200
    assert b'one@example.test' in first_profile.data
    second_profile = c2.get('/passenger/profile')
    assert second_profile.status_code == 200
    assert b'two@example.test' in second_profile.data
    first=c1.post(f'/passenger/hold/{trip_id}',data={'seats':'2B'})
    assert first.status_code==200
    with app.app_context():
        from app.models import SeatHold
        first_hold=SeatHold.query.filter_by(trip_id=trip_id,seat_no='2B').one()
        first_owner_id=first_hold.user_id
        first_expiry=first_hold.expires_at
        assert first_owner_id == first_user_id
        assert first_owner_id != second_user_id
        assert first_expiry > datetime.utcnow(), 'A newly created eight-minute hold must still be active.'
    response=c2.post(f'/passenger/hold/{trip_id}',data={'seats':'2B'})
    assert response.status_code==409
    assert response.json['ok'] is False
    assert 'held by another passenger' in response.json['message']
    with app.app_context():
        holds=SeatHold.query.filter_by(trip_id=trip_id,seat_no='2B').all()
        second_owner_id=User.query.filter_by(email='two@example.test').first().id
        assert len(holds)==1
        assert holds[0].user_id==first_owner_id
        assert holds[0].user_id != second_owner_id
        assert holds[0].expires_at==first_expiry


def test_same_passenger_can_replace_their_own_seat_hold(app):
    with app.app_context():
        trip=make_trip(); trip_id=trip.id
    client=app.test_client()
    login_passenger(client, 'replace@example.test')
    first=client.post(f'/passenger/hold/{trip_id}',data={'seats':'1A'})
    second=client.post(f'/passenger/hold/{trip_id}',data={'seats':'1B'})
    assert first.status_code==200 and second.status_code==200
    with app.app_context():
        from app.models import SeatHold
        rows=SeatHold.query.filter_by(trip_id=trip_id).all()
        assert len(rows)==1
        assert rows[0].seat_no=='1B'


def test_2_plus_1_seat_map_renders_three_seats_per_row(app):
    with app.app_context():
        trip=make_trip()
        trip.bus.seat_layout='2+1'
        trip_id=trip.id
        db.session.commit()
    client=app.test_client()
    login_passenger(client, 'layout@example.test')
    response=client.get(f'/passenger/book/{trip_id}')
    assert response.status_code==200
    assert b'value="1C"' in response.data
    assert b'value="1D"' not in response.data


def test_seat_layout_validation_supports_2_plus_1_and_2_plus_2(app):
    from app.routes import valid_seats
    with app.app_context():
        trip=make_trip()
        trip.bus.seat_layout='2+1'
        assert valid_seats(trip, ['1A','1B','1C'])
        assert not valid_seats(trip, ['1D'])
        trip.bus.seat_layout='2+2'
        assert valid_seats(trip, ['1A','1B','1C','1D'])


def test_expired_hold_is_removed(app, client):
    with app.app_context():
        trip=make_trip(); trip_id=trip.id
    login_passenger(client)
    client.post(f'/passenger/hold/{trip_id}',data={'seats':'3C'})
    with app.app_context():
        from app.models import SeatHold
        hold=SeatHold.query.filter_by(trip_id=trip_id,seat_no='3C').first()
        hold.expires_at=datetime.utcnow()-timedelta(seconds=1); db.session.commit()
    response=client.get(f'/passenger/book/{trip_id}')
    assert response.status_code==200
    with app.app_context():
        assert SeatHold.query.filter_by(trip_id=trip_id,seat_no='3C').first() is None


def test_demo_payment_pdf_ticket_and_reward_reversal(app, client):
    with app.app_context():
        trip=make_trip(); trip_id=trip.id
    login_passenger(client)
    hold=client.post(f'/passenger/hold/{trip_id}',data={'seats':'4A'})
    assert hold.status_code==200
    client.post(f'/passenger/book/{trip_id}',data={'seats':'4A','seat_gender':'female','passenger_names':'Asha Kumar'})
    with app.app_context():
        booking=Booking.query.order_by(Booking.id.desc()).first(); booking_id=booking.id
        assert booking.passenger_names == 'Asha Kumar'
    client.post(f'/passenger/pay/{booking_id}',data={'method':'Demo UPI','result':'success'})
    ticket=client.get(f'/passenger/ticket/{booking_id}.pdf')
    assert ticket.status_code==200
    assert ticket.data.startswith(b'%PDF')
    with app.app_context():
        user=User.query.filter_by(email='p@example.test').first()
        assert user.loyalty_points==5
    client.post(f'/passenger/cancel/{booking_id}')
    with app.app_context():
        user=User.query.filter_by(email='p@example.test').first()
        booking=db.session.get(Booking,booking_id)
        assert booking.status=='cancelled'
        assert user.loyalty_points==0
        assert len(booking.refunds)==1


def test_tracking_requires_paid_booking_and_returns_simulated_location(app, client):
    with app.app_context():
        trip = make_trip()
        trip_id = trip.id
    login_passenger(client, 'tracker@example.test')
    client.post(f'/passenger/hold/{trip_id}', data={'seats':'5A'})
    client.post(f'/passenger/book/{trip_id}', data={'seats':'5A'})
    with app.app_context():
        booking = Booking.query.order_by(Booking.id.desc()).first()
        booking_id = booking.id
    assert client.get(f'/passenger/tracking/{booking_id}').status_code == 403
    client.post(f'/passenger/pay/{booking_id}', data={'method':'Demo UPI','result':'success'})
    page = client.get(f'/passenger/tracking/{booking_id}')
    assert page.status_code == 200
    position = client.get(f'/passenger/tracking/{booking_id}/position')
    assert position.status_code == 200
    assert position.json['ok'] is True
    assert position.json['source'] == 'simulated'
    assert 0 <= position.json['progress'] <= 100


def test_tracking_is_private_to_booking_owner(app):
    with app.app_context():
        trip = make_trip(); trip_id = trip.id
        owner = User(name='Owner', email='owner-track@example.test', role='passenger')
        owner.set_password('StrongPass123!'); db.session.add(owner); db.session.flush()
        booking = Booking(reference='BVTRACK000001', user_id=owner.id, trip_id=trip_id, seats='6A', total=500, payment_status='paid')
        db.session.add(booking); db.session.commit(); booking_id = booking.id
    other = app.test_client()
    login_passenger(other, 'not-owner@example.test')
    assert other.get(f'/passenger/tracking/{booking_id}').status_code == 404


def test_passenger_can_save_and_delete_own_traveller_profile(app, client):
    from app.models import PassengerProfile
    login_passenger(client, 'traveller@example.test')
    response=client.post('/passenger/travellers',data={'name':'Family Member','age':'32','gender':'female','phone':'9876543210','seat_preference':'window'},follow_redirects=True)
    assert response.status_code==200
    with app.app_context():
        profile=PassengerProfile.query.filter_by(name='Family Member').one()
        profile_id=profile.id
        assert profile.seat_preference=='window'
    response=client.post(f'/passenger/travellers/{profile_id}/delete',follow_redirects=True)
    assert response.status_code==200
    with app.app_context():
        assert PassengerProfile.query.get(profile_id) is None


def test_passenger_cannot_view_or_delete_another_users_traveller(app):
    from app.models import PassengerProfile
    owner=app.test_client(); other=app.test_client()
    login_passenger(owner,'owner@example.test'); login_passenger(other,'other@example.test')
    with app.app_context():
        user=User.query.filter_by(email='owner@example.test').one()
        profile=PassengerProfile(user_id=user.id,name='Private Traveller',age=25,gender='unspecified')
        db.session.add(profile); db.session.commit(); profile_id=profile.id
    response=other.post(f'/passenger/travellers/{profile_id}/delete')
    assert response.status_code==404
    with app.app_context():
        assert PassengerProfile.query.get(profile_id) is not None


def test_saved_traveller_details_are_snapshotted_in_booking(app):
    from app.models import PassengerProfile, BookingTraveller, SeatHold
    trip=None
    client=app.test_client(); login_passenger(client,'saved@example.test')
    with app.app_context():
        trip=make_trip(); trip_id=trip.id
        user=User.query.filter_by(email='saved@example.test').one()
        profile=PassengerProfile(user_id=user.id,name='A Traveller',age=29,gender='female',seat_preference='window')
        db.session.add(profile); db.session.commit(); profile_id=profile.id
    assert client.post(f'/passenger/hold/{trip_id}',data={'seats':'1A'}).status_code==200
    response=client.post(f'/passenger/book/{trip_id}',data={'seats':'1A','traveller_profiles':str(profile_id)},follow_redirects=False)
    assert response.status_code==302
    with app.app_context():
        saved=BookingTraveller.query.one()
        assert (saved.name,saved.age,saved.seat_no,saved.seat_preference)==('A Traveller',29,'1A','window')


def test_operator_can_configure_trip_stops_and_passenger_booking_snapshots_them(app):
    from app.models import TripStop, BookingStopSelection
    with app.app_context():
        trip = make_trip()
        trip_id = trip.id
        operator_id = trip.bus.operator_id
        operator_user = db.session.get(User, operator_id)
        operator_user.status = 'approved'
        db.session.commit()
    op_client = app.test_client()
    op_client.post('/auth/login', data={'email':'op@example.test','password':'StrongPass123!'})
    first = op_client.post(f'/operator/trip/{trip_id}/stops', data={
        'name':'Salem Junction','landmark':'Near railway station','stop_type':'boarding',
        'stop_order':'1','extra_charge':'20'
    })
    second = op_client.post(f'/operator/trip/{trip_id}/stops', data={
        'name':'Central Bus Stand','landmark':'Platform 3','stop_type':'drop',
        'stop_order':'2','extra_charge':'10'
    })
    assert first.status_code == 302 and second.status_code == 302
    passenger_client = app.test_client()
    login_passenger(passenger_client, 'stop-user@example.test')
    assert passenger_client.post(f'/passenger/hold/{trip_id}', data={'seats':'1A'}).status_code == 200
    booking_response = passenger_client.post(f'/passenger/book/{trip_id}', data={
        'seats':'1A','boarding_stop':'1','drop_stop':'2'
    }, follow_redirects=False)
    assert booking_response.status_code == 302
    with app.app_context():
        booking = Booking.query.order_by(Booking.id.desc()).first()
        assert booking.total == 530
        snapshot = BookingStopSelection.query.filter_by(booking_id=booking.id, direction='outbound').one()
        assert snapshot.boarding_name == 'Salem Junction'
        assert snapshot.drop_name == 'Central Bus Stand'
        stop = TripStop.query.filter_by(trip_id=trip_id, name='Salem Junction').one()
        stop.active = False
        db.session.commit()
        assert snapshot.boarding_name == 'Salem Junction'


def test_invalid_or_out_of_order_trip_stop_is_rejected(app):
    from app.models import TripStop
    from app.routes import selected_trip_stops
    with app.app_context():
        trip = make_trip()
        a = TripStop(trip_id=trip.id, name='Later', stop_type='boarding', stop_order=3, extra_charge=0)
        b = TripStop(trip_id=trip.id, name='Earlier', stop_type='drop', stop_order=2, extra_charge=0)
        db.session.add_all([a,b]); db.session.commit()
        with pytest.raises(ValueError):
            selected_trip_stops(trip, a.id, b.id)


def test_homepage_search_form_has_source_destination_date(client):
    response = client.get('/')
    assert response.status_code == 200
    html = response.data.decode('utf-8')
    assert 'name="from"' in html
    assert 'name="to"' in html
    assert 'name="date"' in html
    assert 'action="/search"' in html


def test_login_and_register_pages_render(client):
    login = client.get('/auth/login')
    assert login.status_code == 200
    assert b'name="email"' in login.data
    assert b'name="password"' in login.data
    register = client.get('/auth/register')
    assert register.status_code == 200
    assert b'name="name"' in register.data
    assert b'name="role"' in register.data


def test_admin_sidebar_renders_navigation_links(client, app):
    with app.app_context():
        user = User(name='Admin Pro', email='adminpro@example.test', role='admin', status='active')
        user.set_password('StrongAdmin123!')
        db.session.add(user); db.session.commit()
    client.post('/auth/login', data={'email': 'adminpro@example.test', 'password': 'StrongAdmin123!'})
    response = client.get('/admin/dashboard')
    assert response.status_code == 200
    assert b'Operators management' in response.data
    assert b'Security logs' in response.data
    assert b'Commission rules' in response.data
    assert b'Bookings CSV' in response.data


def test_operator_dashboard_renders_trip_booking_count(client, app):
    with app.app_context():
        op = User(name='Operator', email='opdash@example.test', role='operator', status='approved')
        op.set_password('StrongOperator123!')
        db.session.add(op); db.session.flush()
        bus = Bus(operator_id=op.id, name='Express', number='TN09DASH', seats=36)
        route = BusRoute(operator_id=op.id, source='Salem', destination='Chennai')
        db.session.add_all([bus, route]); db.session.flush()
        departure = datetime.now() + timedelta(days=1)
        trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure, arrival=departure + timedelta(hours=5), fare=500)
        db.session.add(trip); db.session.commit()
        trip_id = trip.id
    client.post('/auth/login', data={'email': 'opdash@example.test', 'password': 'StrongOperator123!'})
    response = client.get(f'/operator/dashboard?trip_id={trip_id}')
    assert response.status_code == 200
    assert b'Total bookings for this trip' in response.data
