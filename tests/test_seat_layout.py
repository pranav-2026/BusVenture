import pytest
from datetime import datetime, timedelta
from app.extensions import db
from app.models import User, Bus, BusRoute, GeometryLayout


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

