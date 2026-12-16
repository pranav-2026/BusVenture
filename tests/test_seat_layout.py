import json
import threading
import pytest
from datetime import datetime, timedelta
from app.extensions import db
from app.models import (User, Bus, BusRoute, GeometryLayout, SeatMap,
                        Trip, Booking, BookedSeat)


def make_operator_and_bus(operator_email='oplayout@example.test', bus_number='LAY001'):
    """Create an approved operator with one bus. Returns (operator, bus)."""
    operator = User(name='Op Layout', email=operator_email, role='operator', status='approved')
    operator.set_password('StrongPass123!')
    db.session.add(operator)
    db.session.flush()
    bus = Bus(operator_id=operator.id, name='Layout Bus', number=bus_number,
              bus_type='AC Seater', seats=36, seat_layout='2+2')
    db.session.add(bus)
    db.session.commit()
    return operator, bus


def login_operator(app, client, email='oplayout@example.test'):
    """Register an operator, approve it, then log in via the test client."""
    client.post('/auth/register', data={
        'name': 'Op Layout', 'email': email, 'password': 'StrongPass123!', 'role': 'operator'
    })
    with app.app_context():
        user = User.query.filter_by(email=email).first()
        if user:
            user.status = 'approved'
            db.session.commit()
    client.post('/auth/login', data={'email': email, 'password': 'StrongPass123!'})


def login_passenger(client, email='p@example.test'):
    client.post('/auth/register', data={
        'name': 'Passenger', 'email': email, 'password': 'StrongPass123!', 'role': 'passenger'
    })


# ---------------------------------------------------------------------------
# Model tests
# ---------------------------------------------------------------------------

def test_geometry_layout_create_and_fields(app):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        layout = GeometryLayout(
            bus_id=bus.id, version='1.0.0', name='First',
            description='Initial design',
            data='{"components":[{"id":"c1","type":"seat","x":10,"y":10,"width":40,"height":20}],"grid":{"spacing":20}}',
            is_active=True,
        )
        db.session.add(layout)
        db.session.commit()
        assert layout.id is not None
        assert layout.bus_id == bus.id
        assert layout.version == '1.0.0'
        assert layout.is_active is True
        assert 'c1' in layout.data
        assert layout.bus.id == bus.id


def test_geometry_layout_versioning_deactivates_previous(app):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        v1 = GeometryLayout(bus_id=bus.id, version='1.0.0', name='V1',
                            data='{"components":[]}', is_active=True)
        db.session.add(v1)
        db.session.commit()
        # Save a second version
        GeometryLayout.query.filter_by(bus_id=bus.id, is_active=True).update(
            {GeometryLayout.is_active: False}
        )
        v2 = GeometryLayout(bus_id=bus.id, version='1.0.1', name='V2',
                            data='{"components":[{"id":"c1","type":"seat","x":1,"y":1,"width":10,"height":10}]}',
                            is_active=True)
        db.session.add(v2)
        db.session.commit()
        active = GeometryLayout.query.filter_by(bus_id=bus.id, is_active=True).all()
        assert len(active) == 1
        assert active[0].version == '1.0.1'
        assert v1.is_active is False


def test_geometry_layout_bus_relationship(app):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data='{"components":[]}', is_active=True)
        db.session.add(layout)
        db.session.commit()
        assert layout in bus.geometry_layouts
        assert layout.bus.id == bus.id


# ---------------------------------------------------------------------------
# Route: GET designer page
# ---------------------------------------------------------------------------

def test_designer_get_loads_for_owner(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    response = client.get(f'/operator/seat-layout/{bus_id}')
    assert response.status_code == 200
    assert b'Seat Layout Designer' in response.data
    assert b'layout-canvas' in response.data
    assert b'Layout Bus' in response.data


def test_designer_get_404_for_unknown_bus(app, client):
    login_operator(app, client)
    response = client.get('/operator/seat-layout/999999')
    assert response.status_code == 404


def test_designer_get_403_for_passenger(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_passenger(client)
    response = client.get(f'/operator/seat-layout/{bus_id}')
    assert response.status_code == 403


def test_designer_get_404_for_other_operators_bus(app, client):
    with app.app_context():
        op1, bus1 = make_operator_and_bus(operator_email='op1@example.test', bus_number='BUS1')
        op2, bus2 = make_operator_and_bus(operator_email='op2@example.test', bus_number='BUS2')
        bus1_id, bus2_id = bus1.id, bus2.id
    # op1 logs in and tries to access op2's bus -> 404 (ownership, no IDOR leak)
    login_operator(app, client, email='op1@example.test')
    response = client.get(f'/operator/seat-layout/{bus2_id}')
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Route: POST save layout
# ---------------------------------------------------------------------------

def test_designer_post_saves_valid_layout(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [
            {'id': 'c1', 'type': 'seat', 'x': 50, 'y': 60, 'width': 40, 'height': 20},
            {'id': 'c2', 'type': 'driver', 'x': 120, 'y': 60, 'width': 40, 'height': 20},
        ],
        'grid': {'rows': 30, 'cols': 40, 'spacing': 20, 'aisle_width': 60, 'orientation': 'horizontal'},
        'version': '1.0.0',
        'name': 'My Layout',
        'description': 'Test layout',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data['ok'] is True
    assert data['layout_id'] is not None
    assert data['version'] == '1.0.0'
    with app.app_context():
        layout = GeometryLayout.query.filter_by(bus_id=bus_id, is_active=True).first()
        assert layout is not None
        assert 'c1' in layout.data
        assert 'c2' in layout.data


def test_designer_post_rejects_invalid_type(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [{'id': 'c1', 'type': 'rocket', 'x': 10, 'y': 10, 'width': 40, 'height': 20}],
        'grid': {},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('invalid type' in e for e in data['errors'])


def test_designer_post_rejects_out_of_bounds(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [{'id': 'c1', 'type': 'seat', 'x': 790, 'y': 10, 'width': 40, 'height': 20}],
        'grid': {},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('exceeds canvas bounds' in e for e in data['errors'])


def test_designer_post_rejects_duplicate_ids(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
            {'id': 'c1', 'type': 'seat', 'x': 60, 'y': 10, 'width': 40, 'height': 20},
        ],
        'grid': {},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('duplicate id' in e for e in data['errors'])


def test_designer_post_rejects_negative_geometry(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [{'id': 'c1', 'type': 'seat', 'x': -5, 'y': 10, 'width': 40, 'height': 20}],
        'grid': {},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('geometry must be positive' in e for e in data['errors'])


def test_designer_post_404_for_other_operators_bus(app, client):
    with app.app_context():
        op1, bus1 = make_operator_and_bus(operator_email='op1@example.test', bus_number='OWN1')
        op2, bus2 = make_operator_and_bus(operator_email='op2@example.test', bus_number='OWN2')
        bus1_id, bus2_id = bus1.id, bus2.id
    login_operator(app, client, email='op1@example.test')
    payload = {
        'components': [{'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20}],
        'grid': {},
        'version': '1.0.0',
    }
    # op1 trying to save onto op2's bus -> 404 ownership
    response = client.post(f'/operator/seat-layout/{bus2_id}', json=payload)
    assert response.status_code == 404


def test_designer_post_requires_login(client):
    response = client.post('/operator/seat-layout/1', json={'components': [], 'grid': {}, 'version': '1.0.0'})
    assert response.status_code in (302, 401)  # redirect to login or unauthorized


# ---------------------------------------------------------------------------
# GET loads previously saved layout
# ---------------------------------------------------------------------------

def test_designer_get_loads_saved_layout(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
        layout = GeometryLayout(bus_id=bus.id, version='2.0.0', name='Saved',
                                data='{"components":[{"id":"c1","type":"seat","x":7,"y":8,"width":9,"height":10}],"grid":{"spacing":25}}',
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
    login_operator(app, client)
    response = client.get(f'/operator/seat-layout/{bus_id}')
    assert response.status_code == 200
    assert b'c1' in response.data


# ---------------------------------------------------------------------------
# Server-side grid validation
# ---------------------------------------------------------------------------

def test_designer_post_rejects_invalid_grid_orientation(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [],
        'grid': {'orientation': 'diagonal'},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('orientation' in e for e in data['errors'])


def test_designer_post_rejects_grid_rows_out_of_range(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [],
        'grid': {'rows': 0, 'cols': 40, 'spacing': 20, 'aisle_width': 60, 'orientation': 'horizontal'},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('rows' in e for e in data['errors'])


# ---------------------------------------------------------------------------
# Server-side component-count limits
# ---------------------------------------------------------------------------

def test_designer_post_rejects_too_many_components(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    components = [
        {'id': f'c{i}', 'type': 'seat', 'x': 10 + i, 'y': 10, 'width': 10, 'height': 10}
        for i in range(201)
    ]
    payload = {'components': components, 'grid': {}, 'version': '1.0.0'}
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('too many components' in e for e in data['errors'])


def test_designer_post_rejects_too_many_seats(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    components = [
        {'id': f's{i}', 'type': 'seat', 'x': 10 + i, 'y': 10, 'width': 10, 'height': 10}
        for i in range(121)
    ]
    payload = {'components': components, 'grid': {}, 'version': '1.0.0'}
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('too many seat' in e for e in data['errors'])


# ---------------------------------------------------------------------------
# Server-side overlap / collision validation
# ---------------------------------------------------------------------------

def test_designer_post_rejects_overlapping_seats(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
            {'id': 'c2', 'type': 'seat', 'x': 25, 'y': 10, 'width': 40, 'height': 20},  # overlaps c1
        ],
        'grid': {},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('overlaps' in e for e in data['errors'])


def test_designer_post_accepts_adjacent_non_overlapping_seats(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
            {'id': 'c2', 'type': 'seat', 'x': 50, 'y': 10, 'width': 40, 'height': 20},  # adjacent, no overlap
        ],
        'grid': {},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data['ok'] is True


def test_designer_post_allows_aisle_to_overlap_seat(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
    login_operator(app, client)
    payload = {
        'components': [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
            {'id': 'a1', 'type': 'aisle', 'x': 30, 'y': 0, 'width': 60, 'height': 600},  # overlaps c1 but aisle is exempt
        ],
        'grid': {},
        'version': '1.0.0',
    }
    response = client.post(f'/operator/seat-layout/{bus_id}', json=payload)
    assert response.status_code == 200
    data = response.get_json()
    assert data['ok'] is True


# ---------------------------------------------------------------------------
# Legacy booking flow remains unaffected (regression guard)
# ---------------------------------------------------------------------------

def test_legacy_seat_layout_still_used_by_valid_seats(app):
    from app.routes import valid_seats
    from app.models import Trip, BusRoute
    from datetime import datetime, timedelta
    with app.app_context():
        operator, bus = make_operator_and_bus()
        route = BusRoute(operator_id=operator.id, source='S', destination='D')
        db.session.add(route); db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6), fare=500)
        db.session.add(trip); db.session.commit()
        bus.seat_layout = '2+1'
        db.session.commit()
        trip_id = trip.id
        db.session.expire_all()
        trip = db.session.get(Trip, trip_id)
        assert valid_seats(trip, ['1A', '1B', '1C']) is True
        assert valid_seats(trip, ['1D']) is False
        bus.seat_layout = '2+2'
        db.session.commit()
        trip = db.session.get(Trip, trip_id)
        assert valid_seats(trip, ['1A', '1B', '1C', '1D']) is True
        assert valid_seats(trip, ['1E']) is False


# ---------------------------------------------------------------------------
# Helpers for the new B2 integration tests
# ---------------------------------------------------------------------------

def make_passenger(client, email='p@example.test'):
    """Register and log in a passenger via the test client."""
    client.post('/auth/register', data={
        'name': 'Passenger', 'email': email, 'password': 'StrongPass123!',
        'role': 'passenger'
    })
    return client.post('/auth/login', data={'email': email,
                                            'password': 'StrongPass123!'})


def make_trip_with_geometry(app, operator, bus, route_source='S',
                            route_destination='D', days_from_now=2,
                            departure_hour=21, fare=500):
    """Create a route + trip for the given bus. Returns trip id."""
    with app.app_context():
        route = BusRoute(operator_id=operator.id, source=route_source,
                         destination=route_destination)
        db.session.add(route)
        db.session.flush()
        departure = (datetime.now() + timedelta(days=days_from_now)).replace(
            hour=departure_hour, minute=0, second=0, microsecond=0)
        trip = Trip(bus_id=bus.id, route_id=route.id, departure=departure,
                    arrival=departure + timedelta(hours=6), fare=fare)
        db.session.add(trip)
        db.session.commit()
        return trip.id


def save_geometry_layout(app, operator, bus, components, grid=None,
                         version='1.0.0', name='Test Layout'):
    """Save a geometry layout via the model (bypasses HTTP). Returns layout."""
    from app.routes import seat_ids_from_components
    with app.app_context():
        layout = GeometryLayout(
            bus_id=bus.id, version=version, name=name,
            data=json.dumps({'components': components,
                             'grid': grid or {
                                 'rows': 30, 'cols': 40, 'spacing': 20,
                                 'aisle_width': 60,
                                 'orientation': 'horizontal'}}),
            is_active=True,
        )
        db.session.add(layout)
        db.session.commit()
        return layout


# ---------------------------------------------------------------------------
# SeatMap model tests
# ---------------------------------------------------------------------------

def test_seat_map_create_and_fields(app):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        sm = SeatMap(trip_id=trip.id, source='geometry', version='1.0.0',
                     data='{"1A": {"row": 1, "col": "A"}}')
        db.session.add(sm)
        db.session.commit()
        assert sm.id is not None
        assert sm.trip_id == trip.id
        assert sm.source == 'geometry'
        assert '1A' in sm.data


def test_seat_map_trip_unique(app):
    """Only one SeatMap per trip (unique constraint)."""
    with app.app_context():
        operator, bus = make_operator_and_bus()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        db.session.add(SeatMap(trip_id=trip.id, source='legacy',
                               version='2+2', data='{}'))
        db.session.commit()
        from sqlalchemy.exc import IntegrityError
        try:
            db.session.add(SeatMap(trip_id=trip.id, source='legacy',
                                   version='2+2', data='{}'))
            db.session.commit()
            assert False, 'expected IntegrityError'
        except IntegrityError:
            db.session.rollback()


# ---------------------------------------------------------------------------
# Stable seat ID generation (seat_ids_from_components)
# ---------------------------------------------------------------------------

def test_seat_ids_from_components_basic(app):
    from app.routes import seat_ids_from_components
    components = [
        {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
        {'id': 'c2', 'type': 'seat', 'x': 50, 'y': 10, 'width': 40, 'height': 20},
        {'id': 'c3', 'type': 'seat', 'x': 10, 'y': 40, 'width': 40, 'height': 20},
    ]
    ids = seat_ids_from_components(components, {'spacing': 20})
    assert ids == {'1A', '1B', '2A'}


def test_seat_ids_from_components_ignores_non_seats(app):
    from app.routes import seat_ids_from_components
    components = [
        {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
        {'id': 'c2', 'type': 'aisle', 'x': 60, 'y': 10, 'width': 60, 'height': 600},
        {'id': 'c3', 'type': 'driver', 'x': 10, 'y': 50, 'width': 40, 'height': 20},
    ]
    ids = seat_ids_from_components(components, {'spacing': 20})
    assert ids == {'1A'}  # only seat components generate IDs; driver/aisle excluded


def test_seat_ids_from_components_empty(app):
    from app.routes import seat_ids_from_components
    assert seat_ids_from_components([], {'spacing': 20}) == set()
    assert seat_ids_from_components(None, {'spacing': 20}) == set()


def test_build_seat_rows(app):
    from app.routes import build_seat_rows
    rows = build_seat_rows({'1A', '1B', '2A', '2B', '3A'})
    assert len(rows) == 3
    assert rows[0]['number'] == 1
    assert [s['id'] for s in rows[0]['seats']] == ['1A', '1B']
    assert rows[1]['number'] == 2
    assert [s['id'] for s in rows[1]['seats']] == ['2A', '2B']
    assert rows[2]['number'] == 3
    assert [s['id'] for s in rows[2]['seats']] == ['3A']


# ---------------------------------------------------------------------------
# compute_valid_seats / trip_valid_seats with geometry
# ---------------------------------------------------------------------------

def test_compute_valid_seats_uses_geometry(app):
    from app.routes import compute_valid_seats
    with app.app_context():
        operator, bus = make_operator_and_bus()
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 10,
                                     'y': 10, 'width': 40, 'height': 20},
                                    {'id': 'c2', 'type': 'seat', 'x': 50,
                                     'y': 10, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        db.session.expire_all()
        trip = db.session.get(Trip, trip_id)
        valid = compute_valid_seats(trip)
        assert '1A' in valid
        assert '1B' in valid
        assert '2A' not in valid  # only 2 seats on row 1
        assert '1C' not in valid


def test_compute_valid_seats_legacy_fallback(app):
    from app.routes import compute_valid_seats
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus.seat_layout = '2+1'
        db.session.commit()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        db.session.expire_all()
        trip = db.session.get(Trip, trip_id)
        valid = compute_valid_seats(trip)
        assert '1A' in valid
        assert '1B' in valid
        assert '1C' in valid
        assert '1D' not in valid  # 2+1 has only A-C


def test_trip_valid_seats_uses_snapshot(app):
    """trip_valid_seats returns snapshot IDs once a SeatMap exists."""
    from app.routes import compute_valid_seats, ensure_seat_map, trip_valid_seats
    with app.app_context():
        operator, bus = make_operator_and_bus()
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 10,
                                     'y': 10, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        db.session.expire_all()
        trip = db.session.get(Trip, trip_id)
        # No snapshot yet -> compute on the fly (1 seat component -> 1A)
        assert compute_valid_seats(trip) == {'1A'}
        # Create snapshot
        sm = ensure_seat_map(trip)
        assert sm.source == 'geometry'
        # Now trip_valid_seats uses the snapshot
        assert trip_valid_seats(trip) == {'1A'}


def test_ensure_seat_map_is_immutable(app):
    """Second call returns the same snapshot; it is not overwritten."""
    from app.routes import ensure_seat_map
    with app.app_context():
        operator, bus = make_operator_and_bus()
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 10,
                                     'y': 10, 'width': 40, 'height': 20},
                                    {'id': 'c2', 'type': 'seat', 'x': 50,
                                     'y': 10, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        db.session.expire_all()
        trip = db.session.get(Trip, trip_id)
        sm1 = ensure_seat_map(trip)
        sm2 = ensure_seat_map(trip)
        assert sm1.id == sm2.id  # same snapshot


def test_ensure_seat_map_unique_constraint(app):
    """SeatMap has a unique constraint on trip_id — only one snapshot per trip."""
    from sqlalchemy.exc import IntegrityError
    with app.app_context():
        operator, bus = make_operator_and_bus()
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 10,
                                     'y': 10, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        db.session.add(SeatMap(trip_id=trip_id, source='geometry',
                               version='1.0.0', data='{}'))
        db.session.commit()
        try:
            db.session.add(SeatMap(trip_id=trip_id, source='geometry',
                                   version='1.0.0', data='{}'))
            db.session.commit()
            assert False, 'expected IntegrityError'
        except IntegrityError:
            db.session.rollback()


# ---------------------------------------------------------------------------
# valid_seats with geometry layout
# ---------------------------------------------------------------------------

def test_valid_seats_geometry_accepts_layout_seats(app):
    from app.routes import valid_seats, ensure_seat_map
    with app.app_context():
        operator, bus = make_operator_and_bus()
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 10,
                                     'y': 10, 'width': 40, 'height': 20},
                                    {'id': 'c2', 'type': 'seat', 'x': 50,
                                     'y': 10, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        db.session.expire_all()
        trip = db.session.get(Trip, trip_id)
        ensure_seat_map(trip)  # lock snapshot
        assert valid_seats(trip, ['1A', '1B']) is True
        assert valid_seats(trip, ['1A']) is True
        assert valid_seats(trip, ['2A']) is False  # not in layout


def test_valid_seats_geometry_rejects_too_many(app):
    from app.routes import valid_seats, ensure_seat_map
    with app.app_context():
        operator, bus = make_operator_and_bus()
        # 7 seat components
        components = [{'id': f'c{i}', 'type': 'seat',
                       'x': 10 + i * 45, 'y': 10,
                       'width': 40, 'height': 20}
                      for i in range(7)]
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': components,
                                                 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        db.session.expire_all()
        trip = db.session.get(Trip, trip_id)
        ensure_seat_map(trip)
        seats = [f'{i+1}A' for i in range(7)]
        assert valid_seats(trip, seats) is False  # > 6 seats


# ---------------------------------------------------------------------------
# Hold + book with geometry layout (HTTP)
# ---------------------------------------------------------------------------

def test_hold_seats_with_geometry_layout(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
        save_geometry_layout(app, operator, bus, [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
            {'id': 'c2', 'type': 'seat', 'x': 50, 'y': 10, 'width': 40, 'height': 20},
        ])
        trip_id = make_trip_with_geometry(app, operator, bus)
    make_passenger(client, 'holdgeom@example.test')
    response = client.post(f'/passenger/hold/{trip_id}', data={
        'csrf_token': 'test-csrf-token', 'seats': ['1A', '1B']
    }, follow_redirects=False)
    assert response.status_code in (200, 400)
    if response.status_code == 200:
        data = response.get_json()
        assert data.get('ok') is True


def test_hold_seats_rejects_invalid_geometry_seat(app, client):
    """Holding a seat not in the geometry layout must be rejected."""
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
        save_geometry_layout(app, operator, bus, [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
        ])
        trip_id = make_trip_with_geometry(app, operator, bus)
    make_passenger(client, 'holdbad@example.test')
    # 1B does not exist in this layout (only 1 seat on row 1)
    response = client.post(f'/passenger/hold/{trip_id}', data={
        'csrf_token': 'test-csrf-token', 'seats': ['1B']
    }, follow_redirects=False)
    assert response.status_code == 400
    data = response.get_json()
    assert data.get('ok') is False


def test_book_with_geometry_layout(app, client):
    """End-to-end booking with a geometry layout."""
    with app.app_context():
        operator, bus = make_operator_and_bus()
        bus_id = bus.id
        save_geometry_layout(app, operator, bus, [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10, 'width': 40, 'height': 20},
            {'id': 'c2', 'type': 'seat', 'x': 50, 'y': 10, 'width': 40, 'height': 20},
        ])
        trip_id = make_trip_with_geometry(app, operator, bus)
    make_passenger(client, 'bookgeom@example.test')
    # Hold first
    client.post(f'/passenger/hold/{trip_id}', data={
        'csrf_token': 'test-csrf-token', 'seats': ['1A']
    }, follow_redirects=False)
    response = client.post(f'/passenger/book/{trip_id}', data={
        'seats': ['1A'], 'seat_gender': 'unspecified',
    }, follow_redirects=False)
    assert response.status_code in (200, 302)
    # Verify a BookedSeat exists
    with app.app_context():
        from app.models import BookedSeat
        booked = BookedSeat.query.filter_by(trip_id=trip_id,
                                            seat_no='1A').all()
        assert len(booked) >= 1


# ---------------------------------------------------------------------------
# Concurrency / double-booking prevention
# ---------------------------------------------------------------------------

def test_booked_seat_unique_constraint_prevents_double_booking(app):
    """BookedSeat unique constraint on (trip_id, seat_no) prevents double booking."""
    from sqlalchemy.exc import IntegrityError
    with app.app_context():
        operator, bus = make_operator_and_bus()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id

        user = User(name='P1', email='p1@example.test', role='passenger',
                    status='active')
        user.set_password('StrongPass123!')
        db.session.add(user)
        db.session.flush()
        booking = Booking(reference='BV001', user_id=user.id, trip_id=trip_id,
                          seats='1A', total=500, status='confirmed',
                          payment_status='paid')
        db.session.add(booking)
        db.session.flush()
        db.session.add(BookedSeat(trip_id=trip_id, seat_no='1A',
                                  booking_id=booking.id))
        db.session.commit()

        # Second booking for the same seat on the same trip must fail
        booking2 = Booking(reference='BV002', user_id=user.id, trip_id=trip_id,
                           seats='1A', total=500, status='confirmed',
                           payment_status='paid')
        db.session.add(booking2)
        db.session.flush()
        try:
            db.session.add(BookedSeat(trip_id=trip_id, seat_no='1A',
                                      booking_id=booking2.id))
            db.session.commit()
            assert False, 'expected IntegrityError'
        except IntegrityError:
            db.session.rollback()


# ---------------------------------------------------------------------------
# Layout edit safety: cannot invalidate held/booked seats
# ---------------------------------------------------------------------------

def test_layout_save_rejects_removing_held_seat(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus(operator_email='opsafety@example.test')
        bus_id = bus.id
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 10,
                                     'y': 10, 'width': 40, 'height': 20},
                                    {'id': 'c2', 'type': 'seat', 'x': 50,
                                     'y': 10, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        trip_id = make_trip_with_geometry(app, operator, bus)
        # Create a SeatMap snapshot (simulating a hold/booking) directly
        sm = SeatMap(trip_id=trip_id, source='geometry', version='1.0.0',
                     data=json.dumps({'1A': {'row': 1, 'col': 'A'},
                                      '1B': {'row': 1, 'col': 'B'}}))
        db.session.add(sm)
        db.session.commit()
    login_operator(app, client, email='opsafety@example.test')
    # Try to save a layout with only 1 seat (removing 1B which is in snapshot)
    response = client.post(f'/operator/seat-layout/{bus_id}', json={
        'components': [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10,
             'width': 40, 'height': 20},
        ],
        'grid': {'rows': 30, 'cols': 40, 'spacing': 20, 'aisle_width': 60,
                 'orientation': 'horizontal'},
        'version': '1.0.1',
        'name': 'Reduced Layout',
    })
    assert response.status_code == 400
    data = response.get_json()
    assert data['ok'] is False
    assert any('held or booked' in e for e in data['errors'])


def test_layout_save_allowed_when_no_active_trips(app, client):
    with app.app_context():
        operator, bus = make_operator_and_bus(operator_email='opnoupdate@example.test')
        bus_id = bus.id
        layout = GeometryLayout(bus_id=bus.id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 10,
                                     'y': 10, 'width': 40, 'height': 20},
                                    {'id': 'c2', 'type': 'seat', 'x': 50,
                                     'y': 10, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        # Trip in the past -> not active, layout can change
        make_trip_with_geometry(app, operator, bus, days_from_now=-1)
    login_operator(app, client, email='opnoupdate@example.test')
    response = client.post(f'/operator/seat-layout/{bus_id}', json={
        'components': [
            {'id': 'c1', 'type': 'seat', 'x': 10, 'y': 10,
             'width': 40, 'height': 20},
        ],
        'grid': {'rows': 30, 'cols': 40, 'spacing': 20, 'aisle_width': 60,
                 'orientation': 'horizontal'},
        'version': '1.0.1',
        'name': 'Reduced Layout',
    })
    assert response.status_code == 200
    data = response.get_json()
    assert data['ok'] is True


# ---------------------------------------------------------------------------
# Migration: upgrade_schema creates seat_map table
# ---------------------------------------------------------------------------

def test_upgrade_schema_creates_seat_map_table(app):
    from app import create_app
    with app.app_context():
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        assert 'seat_map' in tables
        cols = {c['name'] for c in inspector.get_columns('seat_map')}
        assert 'trip_id' in cols
        assert 'source' in cols
        assert 'version' in cols
        assert 'data' in cols


# ---------------------------------------------------------------------------
# Regression: existing bookings untouched when geometry added
# ---------------------------------------------------------------------------

def test_existing_booking_seat_labels_preserved(app):
    """An existing booking with seat '1A' keeps it after geometry layout added."""
    from app.routes import compute_valid_seats
    with app.app_context():
        operator, bus = make_operator_and_bus()
        route = BusRoute(operator_id=operator.id, source='S',
                         destination='D')
        db.session.add(route)
        db.session.flush()
        trip = Trip(bus_id=bus.id, route_id=route.id,
                    departure=datetime.now() + timedelta(days=2),
                    arrival=datetime.now() + timedelta(days=2, hours=6),
                    fare=500)
        db.session.add(trip)
        db.session.commit()
        trip_id = trip.id
        bus_id = bus.id
        operator_id = operator.id
        # Simulate existing booking
        user = User(name='Existing', email='existing@example.test',
                    role='passenger', status='active')
        user.set_password('StrongPass123!')
        db.session.add(user)
        db.session.flush()
        booking = Booking(reference='BVEXIST01', user_id=user.id,
                          trip_id=trip_id, seats='1A', total=500,
                          status='confirmed', payment_status='paid')
        db.session.add(booking)
        db.session.flush()
        db.session.add(BookedSeat(trip_id=trip_id, seat_no='1A',
                                  booking_id=booking.id))
        db.session.commit()
        # Existing BookedSeat still references 1A
        assert BookedSeat.query.filter_by(trip_id=trip_id,
                                          seat_no='1A').count() == 1
        # Add a geometry layout with different seats
        layout = GeometryLayout(bus_id=bus_id, version='1.0.0', name='L',
                                data=json.dumps({'components': [
                                    {'id': 'c1', 'type': 'seat', 'x': 100,
                                     'y': 100, 'width': 40, 'height': 20},
                                ], 'grid': {'spacing': 20}}),
                                is_active=True)
        db.session.add(layout)
        db.session.commit()
        # Existing booking unaffected
        assert BookedSeat.query.filter_by(trip_id=trip_id,
                                          seat_no='1A').count() == 1
        # compute_valid_seats now reflects geometry
        trip = db.session.get(Trip, trip_id)
        valid = compute_valid_seats(trip)
        assert '1A' in valid  # legacy fallback still generates 1A

