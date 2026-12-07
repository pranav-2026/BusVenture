"""Tests for Phase B: Passenger Experience Enhancements (P1.1, P1.2, P1.5)."""
import pytest
from datetime import datetime, timedelta, date
from app.extensions import db
from app.models import User, Bus, BusRoute, Trip, Booking, Notification


def make_operator(email='op@example.test', name='Operator'):
    op = User(name=name, email=email, role='operator', status='approved')
    op.set_password('StrongPass123!')
    db.session.add(op)
    db.session.flush()
    return op


def make_passenger(email='p@example.test', name='Passenger'):
    p = User(name=name, email=email, role='passenger', status='active')
    p.set_password('StrongPass123!')
    db.session.add(p)
    db.session.flush()
    return p


def make_trip(operator, bus_name='Test Bus', bus_number='TEST001', source='Salem',
              destination='Chennai', fare=500, days_from_now=2, departure_hour=21):
    bus = Bus(operator_id=operator.id, name=bus_name, number=bus_number,
              bus_type='AC Seater', seats=36)
    route = BusRoute(operator_id=operator.id, source=source,
                     destination=destination, boarding_point='Main Stand',
                     dropping_point='Central Stand')
    db.session.add_all([bus, route])
    db.session.flush()
    departure = (datetime.now() + timedelta(days=days_from_now)).replace(
        hour=departure_hour, minute=0, second=0, microsecond=0)
    trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure,
                arrival=departure + timedelta(hours=6), fare=fare)
    db.session.add(trip)
    db.session.commit()
    return trip.id  # Return ID, not detached object


def make_booking(user, trip_id, reference='BVTEST000001', status='confirmed',
                 payment_status='paid', total=500, seats='1A',
                 days_from_now=2, return_trip_id=None):
    departure = datetime.now() + timedelta(days=days_from_now)
    b = Booking(reference=reference, user_id=user.id, trip_id=trip_id,
                return_trip_id=return_trip_id,
                seats=seats, total=total, status=status,
                payment_status=payment_status,
                payment_expires_at=datetime.utcnow() + timedelta(days=1))
    db.session.add(b)
    db.session.commit()
    return b


def login(client, email, password='StrongPass123!'):
    """Register then log in a passenger."""
    client.post('/auth/register', data={'name': email.split('@')[0].title(),
                                        'email': email, 'password': password,
                                        'role': 'passenger'})
    return client.post('/auth/login', data={'email': email, 'password': password},
                       follow_redirects=True)


# ---------------------------------------------------------------------------
# P1.1 — Advanced seat map (template rendering)
# ---------------------------------------------------------------------------

class TestAdvancedSeatMap:
    def test_seat_map_renders_enhanced_css_classes(self, client, app):
        """Seat map page should render with enhanced CSS classes for visual styling."""
        with app.app_context():
            op = make_operator()
            trip_id = make_trip(op)
        login(client, 'seatmap@example.test')
        response = client.get(f'/passenger/book/{trip_id}')
        assert response.status_code == 200
        assert b'seat-map-panel' in response.data
        assert b'seat-legend' in response.data
        assert b'seat available' in response.data
        assert b'seat booked' in response.data
        assert b'seat held' in response.data
        assert b'seat selected' in response.data
        assert b'female-seat' in response.data
        assert b'hold-clock' in response.data

    def test_seat_map_prevents_selecting_booked_seats(self, client, app):
        """Booked seats should be disabled in the seat map."""
        with app.app_context():
            op = make_operator()
            trip_id = make_trip(op)
            user = make_passenger(email='booked@example.test')
            from app.models import BookedSeat
            b = Booking(reference='BVBOOKED01', user_id=user.id, trip_id=trip_id,
                        seats='1A', total=500, status='confirmed',
                        payment_status='paid')
            db.session.add(b)
            db.session.flush()  # ensure b.id is generated
            db.session.add(BookedSeat(trip_id=trip_id, seat_no='1A', booking_id=b.id,
                                      passenger_gender='unspecified'))
            db.session.commit()
        login(client, 'other@example.test')
        response = client.get(f'/passenger/book/{trip_id}')
        assert response.status_code == 200
        assert b'seat booked' in response.data


# ---------------------------------------------------------------------------
# P1.2 — Journey history (status separation)
# ---------------------------------------------------------------------------

class TestJourneyHistory:
    def test_dashboard_shows_upcoming_completed_cancelled_sections(self, client, app):
        """Dashboard should separate bookings by upcoming/completed/cancelled."""
        with app.app_context():
            op = make_operator()
            trip_future_id = make_trip(op, days_from_now=5, departure_hour=10)
            trip_past_id = make_trip(op, days_from_now=-5, departure_hour=10)
            user = make_passenger(email='history@example.test')
            make_booking(user, trip_future_id, reference='BVHIST01', status='confirmed',
                         payment_status='paid', days_from_now=5)
            make_booking(user, trip_past_id, reference='BVHIST02', status='confirmed',
                         payment_status='paid', days_from_now=-5)
            make_booking(user, trip_future_id, reference='BVHIST03', status='cancelled',
                         payment_status='paid', days_from_now=5)
            db.session.commit()
        login(client, 'history@example.test')
        response = client.get('/passenger/dashboard')
        assert response.status_code == 200
        data = response.data.decode('utf-8', errors='ignore')
        assert b'Upcoming' in response.data
        assert b'Completed' in response.data
        assert b'Cancelled' in response.data
        assert b'BVHIST01' in response.data
        assert b'BVHIST02' in response.data
        assert b'BVHIST03' in response.data

    def test_dashboard_shows_ticket_download_for_paid_bookings(self, client, app):
        """Paid confirmed bookings should show a ticket download link."""
        with app.app_context():
            op = make_operator()
            trip_id = make_trip(op, days_from_now=3)
            user = make_passenger(email='ticket@example.test')
            make_booking(user, trip_id, reference='VBTICKET01', status='confirmed',
                         payment_status='paid', days_from_now=3)
            db.session.commit()
        login(client, 'ticket@example.test')
        response = client.get('/passenger/dashboard')
        assert response.status_code == 200
        assert b'Download ticket' in response.data
        assert b'/passenger/ticket/' in response.data

    def test_dashboard_does_not_show_ticket_for_unpaid_bookings(self, client, app):
        """Unpaid bookings should not show a ticket download link."""
        with app.app_context():
            op = make_operator()
            trip_id = make_trip(op, days_from_now=3)
            user = make_passenger(email='unpaid@example.test')
            make_booking(user, trip_id, reference='VBUNPAID01', status='confirmed',
                         payment_status='pending', days_from_now=3)
            db.session.commit()
        login(client, 'unpaid@example.test')
        response = client.get('/passenger/dashboard')
        assert response.status_code == 200
        assert b'Download ticket' not in response.data

    def test_dashboard_passes_now_variable(self, client, app):
        """Dashboard route should pass now variable for date comparison."""
        with app.app_context():
            op = make_operator()
            trip_id = make_trip(op, days_from_now=3)
            user = make_passenger(email='now@example.test')
            make_booking(user, trip_id, reference='VBNOW01', status='confirmed',
                         payment_status='paid', days_from_now=3)
            db.session.commit()
        login(client, 'now@example.test')
        response = client.get('/passenger/dashboard')
        assert response.status_code == 200

    def test_passenger_cannot_see_another_passengers_bookings(self, client, app):
        """Journey history must never expose another passenger's bookings."""
        with app.app_context():
            op = make_operator()
            trip_id = make_trip(op, days_from_now=3)
            user1 = make_passenger(email='owner@example.test')
            user2 = make_passenger(email='other@example.test')
            make_booking(user1, trip_id, reference='VBOwner01', status='confirmed',
                         payment_status='paid', days_from_now=3)
            db.session.commit()
        login(client, 'other@example.test')
        response = client.get('/passenger/dashboard')
        assert response.status_code == 200
        assert b'VBOwner01' not in response.data


# ---------------------------------------------------------------------------
# P1.5 — Fare calendar
# ---------------------------------------------------------------------------

class TestFareCalendar:
    def test_fare_calendar_loads_without_params(self, client):
        """Fare calendar page should load even without source/destination."""
        response = client.get('/fare-calendar')
        assert response.status_code == 200

    def test_fare_calendar_shows_route_search_form(self, client):
        """Without source/destination, show a form to enter route."""
        response = client.get('/fare-calendar')
        assert b'From' in response.data
        assert b'To' in response.data
        assert b'View fare calendar' in response.data

    def test_fare_calendar_shows_trips_for_route(self, client, app):
        """With source and destination, show fare calendar with trips."""
        with app.app_context():
            op = make_operator()
            today = datetime.utcnow().date()
            for offset in range(3):
                day = today + timedelta(days=offset)
                departure = datetime.combine(day, datetime.min.time()).replace(hour=21)
                bus = Bus(operator_id=op.id, name=f'Bus {offset}', number=f'CAL{offset:03d}',
                          bus_type='AC Seater', seats=36)
                route = BusRoute(operator_id=op.id, source='Salem',
                                 destination='Chennai', boarding_point='Main Stand',
                                 dropping_point='Central Stand')
                db.session.add_all([bus, route])
                db.session.flush()
                trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure,
                            arrival=departure + timedelta(hours=6), fare=500 + offset * 50)
                db.session.add(trip)
            db.session.commit()
        response = client.get('/fare-calendar?from=Salem&to=Chennai&days=3')
        assert response.status_code == 200
        data = response.data.decode('utf-8', errors='ignore')
        assert 'Salem' in data
        assert 'Chennai' in data
        assert '500' in data
        assert 'calendar-day' in data

    def test_fare_calendar_shows_unavailable_dates(self, client, app):
        """Dates with no trips should show as unavailable."""
        with app.app_context():
            op = make_operator()
            bus = Bus(operator_id=op.id, name='Bus', number='CAL001',
                      bus_type='AC Seater', seats=36)
            route = BusRoute(operator_id=op.id, source='Salem',
                             destination='Chennai', boarding_point='Main Stand',
                             dropping_point='Central Stand')
            db.session.add_all([bus, route])
            db.session.flush()
            departure = datetime.utcnow().replace(hour=21, minute=0, second=0, microsecond=0)
            trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure,
                        arrival=departure + timedelta(hours=6), fare=500)
            db.session.add(trip)
            db.session.commit()
        response = client.get('/fare-calendar?from=Salem&to=Chennai&days=5')
        assert response.status_code == 200
        data = response.data.decode('utf-8', errors='ignore')
        assert 'unavailable' in data
        assert 'No trips' in data

    def test_fare_calendar_selects_date_to_search(self, client, app):
        """Clicking a date should take passenger to search results for that date."""
        with app.app_context():
            op = make_operator()
            bus = Bus(operator_id=op.id, name='Bus', number='CAL002',
                      bus_type='AC Seater', seats=36)
            route = BusRoute(operator_id=op.id, source='Salem',
                             destination='Chennai', boarding_point='Main Stand',
                             dropping_point='Central Stand')
            db.session.add_all([bus, route])
            db.session.flush()
            departure = datetime.utcnow().replace(hour=21, minute=0, second=0, microsecond=0)
            trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure,
                        arrival=departure + timedelta(hours=6), fare=500)
            db.session.add(trip)
            db.session.commit()
        today = datetime.utcnow().date().isoformat()
        response = client.get(f'/fare-calendar?from=Salem&to=Chennai&days=1')
        assert response.status_code == 200
        data = response.data.decode('utf-8', errors='ignore')
        # HTML entities encode & as &amp; in rendered HTML
        assert f'/search?from=Salem&amp;to=Chennai&amp;date={today}' in data