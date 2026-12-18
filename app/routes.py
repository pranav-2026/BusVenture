from datetime import datetime, timedelta, date
from functools import wraps
from io import BytesIO
import secrets, string
import json
from urllib.parse import urlparse, urljoin
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort, session, make_response, current_app
from flask_login import login_user, logout_user, login_required, current_user
from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError
from .extensions import db
from .models import (User, Bus, BusRoute, Trip, SeatHold, Booking, Payment, Refund, Coupon, CouponUse,
                     LoyaltyTransaction, Notification, Review, FavouriteRoute, Complaint, TicketVerification, AuditLog, BookedSeat, TripLocation, PassengerProfile, BookingTraveller, TripStop, BookingStopSelection, Driver, GeometryLayout, SeatMap, Commission, PlatformSetting)

main = Blueprint('main', __name__)
auth = Blueprint('auth', __name__)
passenger = Blueprint('passenger', __name__)
operator = Blueprint('operator', __name__)
admin = Blueprint('admin', __name__)


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in roles or current_user.status in ('suspended', 'rejected'):
                abort(403)
            if current_user.role == 'operator' and current_user.status != 'approved':
                flash('Your operator account is awaiting approval.', 'warning')
                return redirect(url_for('main.index'))
            return fn(*args, **kwargs)
        return wrapped
    return decorator


def notify(user_id, title, message, event='general'):
    db.session.add(Notification(user_id=user_id, title=title, message=message, event=event))


def csv_safe(value):
    value=str(value if value is not None else '')
    stripped=value.lstrip()
    return "'"+value if stripped[:1] in ('=', '+', '-', '@', '\t', '\r') else value


def safe_local_redirect(target):
    if not target: return None
    base=urlparse(request.host_url)
    test=urlparse(urljoin(request.host_url,target))
    return target if test.scheme in ('http','https') and test.netloc==base.netloc else None


def ref_code(prefix='BV'):
    return prefix + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(10))


def reverse_booking_rewards(booking):
    # Reverse earned points and restore redeemed points exactly once on cancellation.
    earned = LoyaltyTransaction.query.filter_by(user_id=booking.user_id, note=f'Booking {booking.reference}').first()
    reversal_note = f'Cancellation reversal {booking.reference}'
    already = LoyaltyTransaction.query.filter_by(user_id=booking.user_id, note=reversal_note).first()
    user = db.session.get(User, booking.user_id)
    if earned and not already and earned.points > 0:
        user.loyalty_points = max(0, user.loyalty_points - earned.points)
        db.session.add(LoyaltyTransaction(user_id=user.id, points=-earned.points, note=reversal_note))
    restored = int((booking.loyalty_discount or 0) // 10) * 100
    restore_note = f'Restored redeemed points {booking.reference}'
    if restored and not LoyaltyTransaction.query.filter_by(user_id=user.id, note=restore_note).first():
        user.loyalty_points += restored
        db.session.add(LoyaltyTransaction(user_id=user.id, points=restored, note=restore_note))


def expire_pending_bookings():
    now=datetime.utcnow()
    expired=Booking.query.filter(Booking.status=='confirmed', Booking.payment_status!='paid',
        Booking.payment_expires_at.isnot(None), Booking.payment_expires_at<=now).all()
    for booking in expired:
        booking.status='expired'
        BookedSeat.query.filter_by(booking_id=booking.id).delete(synchronize_session=False)
        notify(booking.user_id,'Payment window expired',f'Booking {booking.reference} expired. The seats are available again.')
    db.session.flush()


def release_expired_holds():
    # Compare Python datetimes rather than relying on SQLite's SQL datetime
    # coercion. This avoids deleting a freshly-created active hold when the
    # database driver serializes its timestamp with a different precision.
    now = datetime.utcnow()
    for hold in SeatHold.query.all():
        if hold.expires_at and hold.expires_at <= now:
            db.session.delete(hold)
    expire_pending_bookings()
    db.session.flush()


def trip_seats(trip):
    release_expired_holds()
    booked_rows = BookedSeat.query.filter_by(trip_id=trip.id).all()
    booked = {x.seat_no for x in booked_rows}
    genders = {x.seat_no: x.passenger_gender for x in booked_rows}
    held = {x.seat_no for x in SeatHold.query.filter_by(trip_id=trip.id).filter(SeatHold.expires_at > datetime.utcnow()).all() if x.user_id != getattr(current_user, 'id', None)}
    db.session.commit()
    return booked, held, genders


def compute_valid_seats(trip):
    """Return the set of valid seat IDs for a trip without writing to the DB.

    Uses the bus's active GeometryLayout if one exists (generating stable IDs such
    as 1A, 1B, 2A from seat components), otherwise falls back to the legacy
    Bus.seat_layout column. Safe to call on GET requests (no DB writes).
    """
    bus = trip.bus
    layout = GeometryLayout.query.filter_by(
        bus_id=bus.id, is_active=True
    ).order_by(GeometryLayout.updated_at.desc()).first()
    if layout:
        return set(generate_seat_map_from_layout(layout).keys())
    # Legacy: seat labels follow the bus layout: 2+2 uses A-D; 2+1 uses A-C.
    columns = 'ABC' if (bus.seat_layout or '2+2') == '2+1' else 'ABCD'
    per_row = len(columns)
    return {
        f'{row}{column}'
        for row in range(1, (bus.seats + per_row - 1) // per_row + 1)
        for column in columns
        if (row - 1) * per_row + columns.index(column) < bus.seats
    }


def seat_ids_from_components(components, grid):
    """Return the set of stable seat IDs that a set of seat components would produce.

    Pure function (no DB writes): seats sorted front-to-back (y) then left-to-right
    (x), grouped into rows by y proximity, assigned row number + column letter.
    Used both for generating SeatMap snapshots and for validating that a proposed
    layout does not invalidate already-held/booked seats.
    """
    if not isinstance(components, list):
        components = []
    seats = [c for c in components
             if isinstance(c, dict) and c.get('type') == 'seat']
    seats.sort(key=lambda c: (float(c.get('y', 0) or 0), float(c.get('x', 0) or 0)))
    spacing = float((grid or {}).get('spacing', 20) or 20)
    row_tolerance = max(spacing / 2, 15)
    rows = []
    current_row = []
    current_y = None
    for seat in seats:
        y = float(seat.get('y', 0) or 0)
        if current_y is None or abs(y - current_y) <= row_tolerance:
            current_row.append(seat)
            if current_y is None:
                current_y = y
        else:
            current_row.sort(key=lambda c: float(c.get('x', 0) or 0))
            rows.append(current_row)
            current_row = [seat]
            current_y = y
    if current_row:
        current_row.sort(key=lambda c: float(c.get('x', 0) or 0))
        rows.append(current_row)
    seat_ids = set()
    for row_idx, row in enumerate(rows, start=1):
        for col_idx in range(len(row)):
            seat_ids.add(f'{row_idx}{chr(ord("A") + col_idx)}')
    return seat_ids


def generate_seat_map_from_layout(layout):
    """Generate a seat_id -> info dict from a GeometryLayout's seat components.

    Seats are sorted front-to-back (y) then left-to-right (x), grouped into rows
    by y proximity, and assigned stable IDs: row number + column letter (1A, 1B...).
    """
    try:
        data = json.loads(layout.data or '{}')
    except (ValueError, TypeError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    components = data.get('components', []) or []
    grid = data.get('grid', {}) or {}
    if not isinstance(components, list):
        components = []
    # Reuse the pure component-to-IDs logic for the IDs, then enrich with info.
    seat_ids = seat_ids_from_components(components, grid)
    seats = [c for c in components if isinstance(c, dict) and c.get('type') == 'seat']
    seats.sort(key=lambda c: (float(c.get('y', 0) or 0), float(c.get('x', 0) or 0)))
    spacing = float(grid.get('spacing', 20) or 20)
    row_tolerance = max(spacing / 2, 15)
    rows = []
    current_row = []
    current_y = None
    for seat in seats:
        y = float(seat.get('y', 0) or 0)
        if current_y is None or abs(y - current_y) <= row_tolerance:
            current_row.append(seat)
            if current_y is None:
                current_y = y
        else:
            current_row.sort(key=lambda c: float(c.get('x', 0) or 0))
            rows.append(current_row)
            current_row = [seat]
            current_y = y
    if current_row:
        current_row.sort(key=lambda c: float(c.get('x', 0) or 0))
        rows.append(current_row)
    seat_map = {}
    for row_idx, row in enumerate(rows, start=1):
        for col_idx, seat in enumerate(row):
            col_letter = chr(ord('A') + col_idx)
            seat_id = f'{row_idx}{col_letter}'
            seat_map[seat_id] = {
                'row': row_idx,
                'col': col_letter,
                'component_id': seat.get('id', f'comp-{row_idx}-{col_idx}'),
                'type': seat.get('type', 'seat'),
                'x': float(seat.get('x', 0) or 0),
                'y': float(seat.get('y', 0) or 0),
                'width': float(seat.get('width', 40) or 40),
                'height': float(seat.get('height', 20) or 20),
            }
    return seat_map


def generate_seat_map_legacy(bus):
    """Generate a seat_id -> info dict from the legacy Bus.seat_layout column."""
    columns = 'ABC' if (bus.seat_layout or '2+2') == '2+1' else 'ABCD'
    per_row = len(columns)
    seat_map = {}
    for row in range(1, (bus.seats + per_row - 1) // per_row + 1):
        for col_idx, column in enumerate(columns):
            if (row - 1) * per_row + col_idx >= bus.seats:
                continue
            seat_id = f'{row}{column}'
            seat_map[seat_id] = {
                'row': row,
                'col': column,
                'component_id': None,
                'type': 'seat',
                'x': None, 'y': None, 'width': None, 'height': None,
            }
    return seat_map


def build_seat_rows(seat_ids):
    """Group seat IDs like '1A', '1B' into rows for the passenger seat map template."""
    import re
    rows = {}
    for sid in seat_ids:
        m = re.match(r'^(\d+)([A-Z]+)$', sid or '')
        if not m:
            continue
        row_num = int(m.group(1))
        col = m.group(2)
        rows.setdefault(row_num, []).append({'id': sid, 'col': col})
    result = []
    for row_num in sorted(rows):
        seats = sorted(rows[row_num], key=lambda s: s['col'])
        result.append({'number': row_num, 'seats': seats})
    return result


def ensure_seat_map(trip):
    """Create (once) an immutable seat-map snapshot for a trip.

    The snapshot locks the valid seat IDs for this trip so that operator layout
    edits can never invalidate seats already held or booked. Existing BookedSeat
    and SeatHold records are merged into the snapshot so that a legacy-to-geometry
    transition never drops a seat that already has a reservation.

    Safe to call concurrently: locks the Bus row (same lock used by
    seat_layout_designer) so layout saves and snapshot creation are serialized.
    Consistent lock order: Bus row only. The unique constraint on trip_id
    deduplicates concurrent creators.
    """
    # Lock the Bus row -- the same lock seat_layout_designer acquires -- so that
    # layout saves and snapshot creation are strictly serialized. Reading the
    # active layout while holding the Bus lock guarantees the snapshot is based
    # on the layout that will not change underneath it.
    bus = db.session.execute(
        db.select(Bus).where(Bus.id == trip.bus_id).with_for_update()
    ).scalar_one()
    existing = SeatMap.query.filter_by(trip_id=trip.id).first()
    if existing:
        return existing
    layout = GeometryLayout.query.filter_by(
        bus_id=bus.id, is_active=True
    ).order_by(GeometryLayout.updated_at.desc()).first()
    if layout:
        seat_data = generate_seat_map_from_layout(layout)
        source = 'geometry'
        version = layout.version
    else:
        seat_data = generate_seat_map_legacy(bus)
        source = 'legacy'
        version = bus.seat_layout or '2+2'

    # Merge existing reservations into the snapshot so a layout change cannot
    # invalidate seats that are already held or booked on this trip.
    booked_seats = {x.seat_no for x in BookedSeat.query.filter_by(trip_id=trip.id).all()}
    active_holds = {x.seat_no for x in SeatHold.query.filter_by(trip_id=trip.id)
                    .filter(SeatHold.expires_at > datetime.now()).all()}
    for seat_id in (booked_seats | active_holds):
        if seat_id not in seat_data:
            seat_data[seat_id] = {
                'row': None, 'col': None, 'component_id': None,
                'type': 'seat', 'x': None, 'y': None, 'width': None, 'height': None,
                'reserved_before_snapshot': True,
            }

    seat_map = SeatMap(
        trip_id=trip.id, source=source, version=version,
        data=json.dumps(seat_data),
    )
    try:
        with db.session.begin_nested():
            db.session.add(seat_map)
            db.session.flush()
        # Do NOT commit here: caller (hold_seats/book) owns transaction
        # boundaries. Committing here would persist unrelated pending changes.
        return seat_map
    except IntegrityError:
        # Another request created the snapshot concurrently; the savepoint was
        # already rolled back by the context manager. Use the existing snapshot.
        return SeatMap.query.filter_by(trip_id=trip.id).first()


def trip_valid_seats(trip):
    """Return the set of valid seat IDs for a trip.

    Uses the immutable SeatMap snapshot if one exists; otherwise computes on the
    fly from the current layout (legacy or geometry). Call ensure_seat_map() first
    when you need to lock the layout before validating holds/bookings.
    """
    seat_map = SeatMap.query.filter_by(trip_id=trip.id).first()
    if seat_map:
        try:
            return set((json.loads(seat_map.data or '{}') or {}).keys())
        except (ValueError, TypeError):
            return set()
    return compute_valid_seats(trip)


def valid_seats(trip, seats):
    """Check that seats are valid, non-empty, within the per-journey limit, and
    all belong to the trip's valid seat set (geometry-aware)."""
    valid_set = trip_valid_seats(trip)
    return bool(seats) and len(seats) <= 6 and set(seats).issubset(valid_set)




# Known demo corridor coordinates. The line between them is illustrative, not a real road path.
DEMO_CITY_COORDS = {
    'salem': (11.6643, 78.1460),
    'chennai': (13.0827, 80.2707),
}

def simulated_trip_position(trip):
    """Return a deterministic demo position based on scheduled journey time."""
    start = DEMO_CITY_COORDS.get(trip.route.source.strip().lower())
    end = DEMO_CITY_COORDS.get(trip.route.destination.strip().lower())
    if not start or not end:
        return None
    now = datetime.now()
    duration = max((trip.arrival - trip.departure).total_seconds(), 60)
    progress = max(0.0, min(1.0, (now - trip.departure).total_seconds() / duration))
    # Keep the demo marker at the start before departure and at the destination after arrival.
    lat = start[0] + (end[0] - start[0]) * progress
    lon = start[1] + (end[1] - start[1]) * progress
    return {'latitude': lat, 'longitude': lon, 'speed_kmh': 0 if progress in (0, 1) else 55,
            'status': 'Not departed' if progress == 0 else ('Arrived' if progress == 1 else 'Moving (simulated)'),
            'progress': round(progress * 100, 1), 'source': 'simulated',
            'updated_at': now.isoformat(timespec='seconds')}


def owned_trip_or_404(trip_id):
    trip = db.session.get(Trip, trip_id)
    if not trip or trip.bus.operator_id != current_user.id: abort(404)
    return trip


# ---------------------------------------------------------------------------
# Maintenance mode enforcement
# ---------------------------------------------------------------------------
@main.before_app_request
def _maintenance_mode_check():
    """When maintenance_mode=on, block public access except auth/admin/static."""
    if request.endpoint == 'static':
        return None
    if request.endpoint and request.endpoint.startswith(('auth.', 'admin.', 'admin_pro.')):
        return None
    if request.endpoint == 'main.maintenance_page':
        return None
    try:
        maintenance = PlatformSetting.query.filter_by(key='maintenance_mode', value='on').first()
    except Exception:
        maintenance = None
    if maintenance:
        if current_user.is_authenticated and current_user.role == 'admin' and current_user.status == 'active':
            return None
        return redirect(url_for('main.maintenance_page'))


@main.route('/maintenance')
def maintenance_page():
    """Public maintenance page shown when the platform is under maintenance."""
    return render_template('maintenance.html')


# ---------------------------------------------------------------------------
# Public journey reference / PNR lookup (Feature 2)
# ---------------------------------------------------------------------------
@main.route('/booking/lookup', methods=['GET', 'POST'])
def booking_lookup():
    """Public page to look up a journey by booking reference and phone number."""
    booking = None
    error = None
    attempts = session.get('lookup_attempts', 0)
    if attempts >= 10:
        error = 'Too many lookup attempts. Please try again later.'
    if request.method == 'POST' and not error:
        reference = (request.form.get('reference') or '').strip().upper()
        phone = (request.form.get('phone') or '').strip()
        if not reference or not phone:
            error = 'Please enter both your booking reference and phone number.'
        else:
            booking = Booking.query.filter_by(reference=reference).first()
            if booking:
                user = db.session.get(User, booking.user_id)
                if not user or user.phone != phone:
                    booking = None
                    error = 'No booking matches those details. Please check your reference and phone number.'
                    session['lookup_attempts'] = attempts + 1
            else:
                error = 'No booking matches those details. Please check your reference and phone number.'
                session['lookup_attempts'] = attempts + 1
    return render_template('booking_lookup.html', booking=booking, error=error)


@main.route('/faq')
def faq():
    """Public help centre / FAQ page."""
    return render_template('faq.html')


@main.route('/')
def index():
    return render_template('index.html')

@main.route('/search')
def search():
    source = request.args.get('from', '').strip()
    destination = request.args.get('to', '').strip()
    day = request.args.get('date', '').strip()
    query = Trip.query.join(Bus).join(BusRoute).filter(Trip.status == 'scheduled', Bus.active.is_(True), Trip.departure >= datetime.now())
    if source: query = query.filter(BusRoute.source.ilike(f'%{source}%'))
    if destination: query = query.filter(BusRoute.destination.ilike(f'%{destination}%'))
    if day:
        try:
            chosen = date.fromisoformat(day)
            query = query.filter(Trip.departure >= datetime.combine(chosen, datetime.min.time()), Trip.departure < datetime.combine(chosen + timedelta(days=1), datetime.min.time()))
        except ValueError: flash('Please choose a valid journey date.', 'warning')
    if request.args.get('ac') == '1': query = query.filter(Bus.bus_type.ilike('%ac%'))
    if request.args.get('sleeper') == '1': query = query.filter(Bus.bus_type.ilike('%sleeper%'))
    if request.args.get('min_fare'):
        try: query = query.filter(Trip.fare >= float(request.args['min_fare']))
        except ValueError: pass
    if request.args.get('max_fare'):
        try: query = query.filter(Trip.fare <= float(request.args['max_fare']))
        except ValueError: pass
    if request.args.get('amenity'): query = query.filter(Bus.amenities.ilike(f"%{request.args['amenity']}%"))
    if request.args.get('bus_type'): query = query.filter(Bus.bus_type.ilike(f"%{request.args['bus_type'].strip()}%"))
    sort = request.args.get('sort', 'departure')
    if sort == 'price':
        query = query.order_by(Trip.fare.asc(), Trip.departure.asc())
    else:
        # SQLite does not reliably subtract stored datetime text values.
        # Fetch the bounded result set and sort durations as Python timedeltas.
        query = query.order_by(Trip.departure.asc())
    trips = query.limit(100).all()
    if sort == 'duration':
        trips.sort(key=lambda item: (item.arrival - item.departure).total_seconds())
    elif sort == 'price':
        trips.sort(key=lambda item: (item.fare, item.departure))
    else:
        trips.sort(key=lambda item: item.departure)
    time_slot = request.args.get('time_slot', '')
    slot_ranges = {'early': (5, 8), 'morning': (8, 12), 'afternoon': (12, 17), 'evening': (17, 21), 'night': (21, 5)}
    if time_slot in slot_ranges:
        start_hour, end_hour = slot_ranges[time_slot]
        if start_hour < end_hour:
            trips = [t for t in trips if start_hour <= t.departure.hour < end_hour]
        else:
            trips = [t for t in trips if t.departure.hour >= start_hour or t.departure.hour < end_hour]
    return_trips = []
    if request.args.get('return_date') and source and destination:
        try:
            rd = date.fromisoformat(request.args['return_date'])
            return_trips = Trip.query.join(Bus).join(BusRoute).filter(Trip.status=='scheduled', Bus.active.is_(True), BusRoute.source.ilike(f'%{destination}%'), BusRoute.destination.ilike(f'%{source}%'), Trip.departure >= max(datetime.now(), datetime.combine(rd,datetime.min.time())), Trip.departure < datetime.combine(rd+timedelta(days=1),datetime.min.time())).order_by(Trip.departure.asc()).limit(30).all()
        except ValueError: flash('Please choose a valid return date.','warning')
    return render_template('search.html', trips=trips, return_trips=return_trips, source=source, destination=destination, day=day, sort=sort)


@main.route('/fare-calendar')
def fare_calendar():
    """Calendar-style fare comparison for a route across multiple dates."""
    source = request.args.get('from', '').strip()
    destination = request.args.get('to', '').strip()
    days_ahead = int(request.args.get('days', '7'))
    if days_ahead < 1 or days_ahead > 30:
        days_ahead = 7

    calendar = []
    if source and destination:
        today = datetime.utcnow().date()
        for offset in range(days_ahead):
            day = today + timedelta(days=offset)
            day_start = datetime.combine(day, datetime.min.time())
            day_end = day_start + timedelta(days=1)
            trips = Trip.query.join(Bus).join(BusRoute).filter(
                Trip.status == 'scheduled',
                Bus.active.is_(True),
                BusRoute.source.ilike(f'%{source}%'),
                BusRoute.destination.ilike(f'%{destination}%'),
                Trip.departure >= day_start,
                Trip.departure < day_end,
            ).order_by(Trip.fare.asc()).all()
            if trips:
                calendar.append({
                    'date': day,
                    'day_name': day.strftime('%a'),
                    'fare': min(t.fare for t in trips),
                    'trip_count': len(trips),
                    'earliest': min(t.departure for t in trips),
                })
            else:
                calendar.append({
                    'date': day,
                    'day_name': day.strftime('%a'),
                    'fare': None,
                    'trip_count': 0,
                    'earliest': None,
                })

    return render_template('fare_calendar.html',
                           calendar=calendar, source=source, destination=destination,
                           days_ahead=days_ahead)


@main.route('/compare')
def compare():
    ids = request.args.getlist('trip') or session.get('compare', [])
    trips = Trip.query.filter(Trip.id.in_(ids)).all() if ids else []
    if trips and len({(t.route.source.lower(), t.route.destination.lower(), t.departure.date()) for t in trips}) > 1:
        flash('Only trips for the same route and date can be compared.', 'warning'); trips = []
    return render_template('compare.html', trips=trips)

@main.route('/verify/<token>')
def verify_ticket(token):
    record = TicketVerification.query.filter_by(token=token).first_or_404()
    booking = db.session.get(Booking, record.booking_id)
    valid = booking.status == 'confirmed' and booking.payment_status == 'paid'
    return render_template('verify.html', booking=booking, valid=valid)

@auth.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password',''); role=request.form.get('role','passenger')
        if role=='operator' and PlatformSetting.query.filter_by(key='operator_registration',value='off').first():
            flash('Operator registration is temporarily disabled by the platform administrator.', 'warning')
        elif not name or len(name)>100 or '@' not in email or len(password)<8 or role not in ('passenger','operator'):
            flash('Enter valid details. Password must contain at least 8 characters.', 'danger')
        elif User.query.filter_by(email=email).first(): flash('That email is already registered.', 'danger')
        else:
            user=User(name=name,email=email,phone=request.form.get('phone','').strip(),role=role,status='pending' if role=='operator' else 'active'); user.set_password(password)
            db.session.add(user); db.session.flush()
            db.session.add(AuditLog(actor_id=user.id,action='account_registered',detail=f'role={role}',category='operator' if role=='operator' else 'security',ip_address=(request.remote_addr or '')[:64],target_type='user',target_id=str(user.id)))
            db.session.commit(); login_user(user)
            if role=='operator': flash('Operator application submitted. Admin approval is required.', 'success')
            else: flash('Welcome to BusVenture!', 'success')
            return redirect(url_for('main.index'))
    return render_template('auth/register.html')

@auth.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        user=User.query.filter_by(email=request.form.get('email','').strip().lower()).first()
        if user and user.check_password(request.form.get('password','')) and user.status not in ('suspended','rejected'):
            login_user(user, remember=request.form.get('remember')=='1')
            return redirect(safe_local_redirect(request.args.get('next')) or url_for('main.index'))
        db.session.add(AuditLog(actor_id=user.id if user else None, action='login_failed', detail='Invalid credentials or inactive account', category='security', ip_address=(request.remote_addr or '')[:64]))
        db.session.commit()
        flash('Login failed. Check your details or account status.', 'danger')
    return render_template('auth/login.html')

@auth.route('/logout', methods=['POST'])
@login_required
def logout():
    db.session.add(AuditLog(actor_id=current_user.id,action='logout',detail='User logged out',category='security',ip_address=(request.remote_addr or '')[:64]))
    db.session.commit(); logout_user(); flash('You have logged out.', 'info'); return redirect(url_for('main.index'))

@passenger.route('/dashboard')
@role_required('passenger')
def dashboard():
    expire_pending_bookings(); db.session.commit()
    bookings=Booking.query.filter_by(user_id=current_user.id).order_by(Booking.created_at.desc()).limit(20).all()
    notifications=Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(10).all()
    now=datetime.utcnow()

    # P1.3 — Generate journey reminders on-demand (24h and 2h before departure)
    for b in bookings:
        if b.status != 'confirmed' or b.payment_status != 'paid':
            continue
        if b.trip.departure <= now:
            continue
        # Check if reminder already exists for this booking reference
        exists = Notification.query.filter(
            Notification.user_id == current_user.id,
            Notification.event == 'journey_reminder',
            Notification.message.like(f'%{b.reference}%')
        ).first()
        if exists:
            continue
        hours_until = (b.trip.departure - now).total_seconds() / 3600
        if 23 <= hours_until <= 25:
            notify(current_user.id, 'Journey reminder — 24 hours',
                   f'Your bus {b.trip.route.source} → {b.trip.route.destination} departs in about 24 hours. Reference: {b.reference}')
        elif 1 <= hours_until <= 3:
            notify(current_user.id, 'Journey reminder — 2 hours',
                   f'Your bus {b.trip.route.source} → {b.trip.route.destination} departs in about 2 hours. Reference: {b.reference}')
    db.session.commit()
    notifications=Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(10).all()
    return render_template('passenger/dashboard.html', bookings=bookings, notifications=notifications, now=now)

@passenger.route('/profile', methods=['GET','POST'])
@role_required('passenger')
def profile():
    if request.method=='POST':
        name=request.form.get('name','').strip()
        new=request.form.get('new_password','')
        if not name:
            flash('Please enter your name.', 'danger')
        elif new and (not current_user.check_password(request.form.get('current_password','')) or len(new)<8):
            flash('Current password is incorrect or the new password is shorter than 8 characters.', 'danger')
        else:
            current_user.name=name[:100]
            current_user.phone=request.form.get('phone','').strip()[:25]
            current_user.preferences=request.form.get('preferences','').strip()[:500]
            if new:
                current_user.set_password(new)
                flash('Password updated.', 'success')
            db.session.commit()
            flash('Profile saved.', 'success')
            return redirect(url_for('passenger.profile'))
    return render_template('passenger/profile.html')

@passenger.route('/travellers', methods=['GET', 'POST'])
@role_required('passenger')
def travellers():
    if request.method == 'POST':
        name=request.form.get('name','').strip()[:100]
        age=request.form.get('age', type=int)
        gender=request.form.get('gender','unspecified')
        phone=request.form.get('phone','').strip()[:25]
        preference=request.form.get('seat_preference','any')
        if not name or age is None or not 1 <= age <= 110 or gender not in ('male','female','unspecified') or preference not in ('any','window','aisle','lower','upper'):
            flash('Enter a valid name, age, gender and seat preference.', 'danger')
        elif PassengerProfile.query.filter_by(user_id=current_user.id).count() >= 8:
            flash('You can save up to 8 traveller profiles.', 'warning')
        else:
            db.session.add(PassengerProfile(user_id=current_user.id,name=name,age=age,gender=gender,phone=phone,seat_preference=preference))
            db.session.commit(); flash('Traveller profile saved.', 'success')
            return redirect(url_for('passenger.travellers'))
    profiles=PassengerProfile.query.filter_by(user_id=current_user.id).order_by(PassengerProfile.name.asc()).all()
    return render_template('passenger/travellers.html', profiles=profiles)

@passenger.route('/travellers/<int:profile_id>/delete', methods=['POST'])
@role_required('passenger')
def delete_traveller(profile_id):
    profile=PassengerProfile.query.filter_by(id=profile_id,user_id=current_user.id).first_or_404()
    db.session.delete(profile); db.session.commit(); flash('Traveller profile deleted.', 'success')
    return redirect(url_for('passenger.travellers'))

@passenger.route('/hold/<int:trip_id>', methods=['POST'])
@role_required('passenger')
def hold_seats(trip_id):
    trip = Trip.query.get_or_404(trip_id)
    if trip.status != 'scheduled' or trip.departure <= datetime.now(): abort(400)
    seats = sorted(set(x.strip().upper() for x in request.form.getlist('seats') if x.strip()))
    # Lock the trip's seat map snapshot before validating, so layout edits cannot
    # invalidate seats being held. The snapshot is immutable once created.
    ensure_seat_map(trip)
    if not valid_seats(trip, seats): return {'ok': False, 'message': 'Choose 1 to 6 valid seats.'}, 400
    try:
        passenger_id = int(current_user.get_id())
        now = datetime.utcnow()
        booked = {x.seat_no for x in BookedSeat.query.filter_by(trip_id=trip.id).all()}
        if booked.intersection(seats):
            raise ValueError('A selected seat is already booked.')

        # Check existing holds BEFORE cleanup. An active hold must never be
        # removed as a side effect of another passenger's request.
        db.session.expire_all()
        # Load matching rows without a SQL datetime comparison. SQLite and
        # other drivers can serialize naive timestamps differently; compare
        # the normalized Python datetimes before expired-hold cleanup.
        matching_holds = SeatHold.query.filter(
            SeatHold.trip_id == trip.id,
            SeatHold.seat_no.in_(seats),
        ).all()
        conflicting_hold = next(
            (hold for hold in matching_holds
             if hold.user_id != passenger_id and hold.expires_at > now), None
        )
        if conflicting_hold:
            raise ValueError('One or more selected seats are temporarily held by another passenger. Choose different seats or try again after the hold expires.')

        # Only after conflict detection may expired holds be cleaned up.
        release_expired_holds()

        # Replace only this passenger's holds after availability is confirmed.
        SeatHold.query.filter_by(trip_id=trip.id, user_id=passenger_id).delete(synchronize_session=False)
        expires_at = now + timedelta(minutes=8)
        for seat in seats:
            db.session.add(SeatHold(trip_id=trip.id, seat_no=seat, user_id=passenger_id,
                                    expires_at=expires_at))
        db.session.flush()  # surface unique-constraint conflicts before returning success
        db.session.commit()
        return {'ok': True, 'expires_in': 480, 'message': 'Seats held for 8 minutes.'}
    except IntegrityError:
        db.session.rollback()
        return {'ok': False, 'message': 'A seat is being held by another passenger. Refresh the seat map.'}, 409
    except ValueError as exc:
        db.session.rollback()
        return {'ok': False, 'message': str(exc)}, 409


def selected_trip_stops(trip, boarding_id, drop_id):
    """Validate stop ownership and return immutable-snapshot source records."""
    stops = {stop.id: stop for stop in TripStop.query.filter_by(trip_id=trip.id, active=True).all()}
    if not stops:
        return None, None
    try:
        boarding = stops.get(int(boarding_id))
        drop = stops.get(int(drop_id))
    except (TypeError, ValueError):
        boarding = drop = None
    if not boarding or not drop or boarding.stop_type not in ('boarding', 'both') or drop.stop_type not in ('drop', 'both'):
        raise ValueError('Choose valid boarding and dropping points for this trip.')
    if boarding.id == drop.id or boarding.stop_order >= drop.stop_order:
        raise ValueError('Dropping point must come after the boarding point.')
    return boarding, drop


def save_booking_stop_snapshot(booking, trip, boarding_id, drop_id, direction):
    boarding, drop = selected_trip_stops(trip, boarding_id, drop_id)
    if boarding is None:
        # Legacy trips retain their route defaults without requiring new configuration.
        boarding_name, drop_name = trip.route.boarding_point, trip.route.dropping_point
        boarding_landmark = drop_landmark = ''
        boarding_charge = drop_charge = 0.0
    else:
        boarding_name, drop_name = boarding.name, drop.name
        boarding_landmark, drop_landmark = boarding.landmark, drop.landmark
        boarding_charge, drop_charge = boarding.extra_charge, drop.extra_charge
    db.session.add(BookingStopSelection(booking_id=booking.id, direction=direction,
        boarding_name=boarding_name, boarding_landmark=boarding_landmark,
        boarding_charge=boarding_charge, drop_name=drop_name, drop_landmark=drop_landmark,
        drop_charge=drop_charge))
    return boarding_charge + drop_charge


@passenger.route('/book/<int:trip_id>', methods=['GET','POST'])
@role_required('passenger')
def book(trip_id):
    trip=Trip.query.get_or_404(trip_id)
    if trip.status!='scheduled' or trip.departure <= datetime.now(): abort(400)
    return_trip = None
    return_id = request.values.get('return_trip', type=int)
    if return_id:
        return_trip = Trip.query.filter_by(id=return_id, status='scheduled').first_or_404()
        if return_trip.route.source.lower() != trip.route.destination.lower() or return_trip.route.destination.lower() != trip.route.source.lower() or return_trip.departure <= trip.departure:
            abort(400, 'Return trip must reverse the route and depart after the outbound trip.')
    if request.method=='POST':
        if PlatformSetting.query.filter_by(key='passenger_booking',value='off').first():
            flash('Online booking is temporarily disabled by the platform administrator.', 'warning')
            return redirect(url_for('main.search'))
        seats=sorted(set(s.strip().upper() for s in request.form.getlist('seats') if s.strip()))
        return_seats=sorted(set(s.strip().upper() for s in request.form.getlist('return_seats') if s.strip()))
        # Lock seat-map snapshots before validating so layout edits cannot invalidate
        # seats being booked. Snapshots are immutable once created.
        ensure_seat_map(trip)
        if return_trip:
            ensure_seat_map(return_trip)
        if not valid_seats(trip, seats) or (return_trip and not valid_seats(return_trip, return_seats)):
            flash('Choose 1 to 6 valid seats for each journey.', 'warning'); return redirect(url_for('passenger.book',trip_id=trip.id,return_trip=return_id))
        coupon_code=request.form.get('coupon','').strip().upper(); discount=0; coupon=None
        # Auto-apply WELCOME10 for genuinely eligible first-time bookers.
        if not coupon_code:
            existing_booking = Booking.query.filter_by(user_id=current_user.id, status='confirmed', payment_status='paid').first()
            if not existing_booking:
                welcome = Coupon.query.filter_by(code='WELCOME10', active=True).first()
                if welcome:
                    used = CouponUse.query.filter_by(coupon_id=welcome.id, user_id=current_user.id).count()
                    if used < welcome.per_user_limit:
                        coupon_code = 'WELCOME10'
        seat_count=len(seats)+(len(return_seats) if return_trip else 0)
        boarding_stop_id=request.form.get('boarding_stop')
        drop_stop_id=request.form.get('drop_stop')
        return_boarding_stop_id=request.form.get('return_boarding_stop')
        return_drop_stop_id=request.form.get('return_drop_stop')
        try:
            outbound_boarding, outbound_drop = selected_trip_stops(trip, boarding_stop_id, drop_stop_id)
            if return_trip:
                inbound_boarding, inbound_drop = selected_trip_stops(
                    return_trip, return_boarding_stop_id, return_drop_stop_id
                )
            else:
                inbound_boarding = inbound_drop = None
        except ValueError as exc:
            flash(str(exc), 'warning')
            return redirect(url_for('passenger.book', trip_id=trip.id, return_trip=return_id))
        # P2.3 -- Intermediate stop selection (optional)
        # Allow passengers to select intermediate stops between full route endpoints
        intermediate_boarding_id = request.form.get('intermediate_boarding_id', type=int)
        intermediate_drop_id = request.form.get('intermediate_drop_id', type=int)
        if intermediate_boarding_id and intermediate_drop_id:
            ob_so = outbound_boarding.stop_order if outbound_boarding else 0
            od_so = outbound_drop.stop_order if outbound_drop else 999
            ib_stop = TripStop.query.get(intermediate_boarding_id)
            id_stop = TripStop.query.get(intermediate_drop_id)
            if ib_stop and id_stop:
                ib_so = ib_stop.stop_order
                id_so = id_stop.stop_order
                if not (ib_so > ob_so and id_so < od_so):
                    raise ValueError('Intermediate stops must lie between the full route boarding and dropping points.')
                outbound_stop_charge = (ib_stop.extra_charge if ib_stop else 0) + (id_stop.extra_charge if id_stop else 0)
            else:
                raise ValueError('Invalid intermediate stop selection.')
        else:
            outbound_stop_charge = (
                (outbound_boarding.extra_charge if outbound_boarding else 0)
                + (outbound_drop.extra_charge if outbound_drop else 0)
            )
        inbound_stop_charge = (
            (inbound_boarding.extra_charge if inbound_boarding else 0)
            + (inbound_drop.extra_charge if inbound_drop else 0)
        )

        # P2.3 -- Intermediate stop selection for return trip (optional)
        # Allow passengers to select intermediate stops between full route endpoints
        intermediate_return_boarding_id = request.form.get('intermediate_return_boarding_id', type=int)
        intermediate_return_drop_id = request.form.get('intermediate_return_drop_id', type=int)
        if intermediate_return_boarding_id and intermediate_return_drop_id:
            ib_so_1 = outbound_boarding.stop_order if outbound_boarding else 0
            od_so_1 = outbound_drop.stop_order if outbound_drop else 999
            ib2_stop = TripStop.query.get(intermediate_return_boarding_id) if intermediate_return_boarding_id else None
            id2_stop = TripStop.query.get(intermediate_return_drop_id) if intermediate_return_drop_id else None
            if ib2_stop and id2_stop:
                ib_so_2 = ib2_stop.stop_order
                id_so_2 = id2_stop.stop_order
                if not (ib_so_2 > ib_so_1 and id_so_2 < od_so_1):
                    raise ValueError('Intermediate stops must lie between the full route boarding and dropping points for return trip as well.')
                inbound_stop_charge = (id2_stop.extra_charge if id2_stop else 0) + (ib2_stop.extra_charge if ib2_stop else 0)
            else:
                raise ValueError('Invalid intermediate stop selection for return trip.')
        else:
            inbound_stop_charge = (
                (inbound_boarding.extra_charge if inbound_boarding else 0)
                + (inbound_drop.extra_charge if inbound_drop else 0)
            )
        subtotal=(trip.fare+outbound_stop_charge)*len(seats)
        if return_trip:
            subtotal += (return_trip.fare+inbound_stop_charge)*len(return_seats)

        # P2.2 — Add-on services
        addon_config = PlatformSetting.query.filter_by(key='addon_services').first()
        addon_services = {}
        addon_total = 0
        selected_addons = request.form.getlist('addon')
        if addon_config:
            try:
                addon_services = json.loads(addon_config.value)
            except Exception:
                addon_services = {}
        seat_count = len(seats) + (len(return_seats) if return_trip else 0)
        for addon_id, addon_info in addon_services.items():
            if addon_id in selected_addons:
                addon_total += float(addon_info.get('price', 0)) * seat_count
        subtotal_with_addons = subtotal + addon_total

        if coupon_code:
            coupon=Coupon.query.filter_by(code=coupon_code,active=True).first()
            used=CouponUse.query.filter_by(coupon_id=coupon.id,user_id=current_user.id).count() if coupon else 0
            total_uses=CouponUse.query.filter_by(coupon_id=coupon.id).count() if coupon else 0
            if not coupon or (coupon.starts_at and coupon.starts_at>datetime.utcnow()) or (coupon.expires_at and coupon.expires_at<datetime.utcnow()) or used>=coupon.per_user_limit or total_uses>=coupon.usage_limit or subtotal<coupon.min_amount:
                flash('Coupon is invalid, expired or its usage limit has been reached.', 'warning'); return redirect(url_for('passenger.book',trip_id=trip.id,return_trip=return_id))
            discount=min(subtotal*coupon.value/100 if coupon.kind=='percent' else coupon.value, coupon.max_discount, subtotal)
        redeem = request.form.get('redeem_points') == '1'
        points_discount = min((current_user.loyalty_points // 100) * 10, max(0, subtotal_with_addons-discount)) if redeem else 0
        loyalty_points_used = int(points_discount // 10) * 100
        # Require an unexpired hold owned by this passenger for every selected seat.
        try:
            release_expired_holds()
            for t, selected in [(trip,seats)] + ([(return_trip,return_seats)] if return_trip else []):
                holds={h.seat_no for h in SeatHold.query.filter_by(trip_id=t.id,user_id=current_user.id).filter(SeatHold.expires_at>datetime.utcnow()).all()}
                if not set(selected).issubset(holds): raise ValueError('Your seat hold expired. Please select your seats again.')
            selected_profile_ids=[]
            for raw_id in request.form.getlist('traveller_profiles'):
                try: selected_profile_ids.append(int(raw_id))
                except (TypeError, ValueError): raise ValueError('Invalid saved traveller selection.')
            selected_profiles=PassengerProfile.query.filter(PassengerProfile.user_id==current_user.id, PassengerProfile.id.in_(selected_profile_ids)).all() if selected_profile_ids else []
            if selected_profile_ids and (len(selected_profile_ids) != len(set(selected_profile_ids)) or len(selected_profiles) != len(set(selected_profile_ids))):
                raise ValueError('One or more saved traveller profiles were not found.')
            if selected_profiles and len(selected_profiles) != len(seats):
                raise ValueError('Choose exactly one saved traveller for each outbound seat, or clear the saved traveller choices.')
            profile_by_id={profile.id: profile for profile in selected_profiles}
            selected_profiles=[profile_by_id[profile_id] for profile_id in selected_profile_ids] if selected_profile_ids else []
            names='; '.join(profile.name for profile in selected_profiles) if selected_profiles else request.form.get('passenger_names','').strip()[:1000]
            addons_json = json.dumps({aid: info for aid, info in addon_services.items() if aid in selected_addons}) if 'addon_services' in locals() else ''
            addons_json = json.dumps({aid: info for aid, info in addon_services.items() if aid in selected_addons}) if 'addon_services' in locals() else ''
            booking=Booking(reference=ref_code(),user_id=current_user.id,trip_id=trip.id,return_trip_id=return_trip.id if return_trip else None,
                seats=','.join(seats),return_seats=','.join(return_seats),
                passenger_names=names,
                total=round(max(0,subtotal_with_addons-discount-points_discount),2),
                discount=round(discount+points_discount,2),loyalty_discount=points_discount,
                payment_expires_at=datetime.utcnow()+timedelta(minutes=10),coupon_code=coupon_code,add_ons=addons_json)
            db.session.add(booking); db.session.flush()
            save_booking_stop_snapshot(
                booking, trip, boarding_stop_id, drop_stop_id, 'outbound'
            )
            if return_trip:
                save_booking_stop_snapshot(
                    booking, return_trip, return_boarding_stop_id, return_drop_stop_id, 'return'
                )
            db.session.add(AuditLog(actor_id=current_user.id,action='booking_created',detail=f'booking={booking.reference}; trip={trip.id}',category='booking',ip_address=(request.remote_addr or '')[:64],target_type='booking',target_id=str(booking.id),after_value=booking.status))
            for seat, profile in zip(seats, selected_profiles):
                db.session.add(BookingTraveller(booking_id=booking.id,profile_id=profile.id,name=profile.name,age=profile.age,gender=profile.gender,seat_no=seat,seat_preference=profile.seat_preference))
            gender=request.form.get('seat_gender','unspecified')
            if gender not in ('male','female','unspecified'): gender='unspecified'
            for t, selected in [(trip,seats)] + ([(return_trip,return_seats)] if return_trip else []):
                for seat in selected: db.session.add(BookedSeat(trip_id=t.id,seat_no=seat,booking_id=booking.id,passenger_gender=gender))
                SeatHold.query.filter_by(trip_id=t.id,user_id=current_user.id).delete(synchronize_session=False)
            if coupon: db.session.add(CouponUse(coupon_id=coupon.id,user_id=current_user.id,booking_id=booking.id))
            if loyalty_points_used:
                current_user.loyalty_points -= loyalty_points_used
                db.session.add(LoyaltyTransaction(user_id=current_user.id,points=-loyalty_points_used,note=f'Redeemed for {booking.reference}'))
            db.session.commit()
        except (IntegrityError, ValueError) as exc:
            db.session.rollback(); flash(str(exc) if isinstance(exc,ValueError) else 'A selected seat was just booked. Please select again.', 'danger'); return redirect(url_for('passenger.book',trip_id=trip.id,return_trip=return_id))
        notify(current_user.id,'Booking created','Your booking is awaiting demo payment.'); db.session.commit()
        return redirect(url_for('passenger.pay',booking_id=booking.id))
    # P2.2 — Add-on services for template
    addon_config = PlatformSetting.query.filter_by(key='addon_services').first()
    addon_services = {}
    if addon_config:
        try:
            addon_services = json.loads(addon_config.value)
        except Exception:
            addon_services = {}
    booked,held,genders=trip_seats(trip)
    return_booked,return_held,return_genders=trip_seats(return_trip) if return_trip else (set(),set(),{})
    # Build structured seat rows from the trip's authoritative valid seat IDs.
    # trip_valid_seats() returns the SeatMap snapshot once one exists (created
    # on first hold/book), so display always matches booking validation even
    # after layout changes. Falls back to compute_valid_seats() for trips
    # without a snapshot yet.
    seat_rows = build_seat_rows(trip_valid_seats(trip))
    for row in seat_rows:
        for seat in row['seats']:
            seat['booked'] = seat['id'] in booked
            seat['held'] = seat['id'] in held
            seat['gender'] = genders.get(seat['id'])
    return_seat_rows = []
    if return_trip:
        return_seat_rows = build_seat_rows(trip_valid_seats(return_trip))
        for row in return_seat_rows:
            for seat in row['seats']:
                seat['booked'] = seat['id'] in return_booked
                seat['held'] = seat['id'] in return_held
                seat['gender'] = return_genders.get(seat['id'])
    return render_template('passenger/book.html',trip=trip,booked=booked,held=held,genders=genders,
        return_trip=return_trip,return_booked=return_booked,return_held=return_held,return_genders=return_genders,
        seat_rows=seat_rows, return_seat_rows=return_seat_rows,
        traveller_profiles=PassengerProfile.query.filter_by(user_id=current_user.id).order_by(PassengerProfile.name.asc()).all(),
        boarding_stops=TripStop.query.filter(TripStop.trip_id==trip.id,TripStop.active.is_(True),TripStop.stop_type.in_(['boarding','both'])).order_by(TripStop.stop_order).all(),
        drop_stops=TripStop.query.filter(TripStop.trip_id==trip.id,TripStop.active.is_(True),TripStop.stop_type.in_(['drop','both'])).order_by(TripStop.stop_order).all(),
        return_boarding_stops=TripStop.query.filter(TripStop.trip_id==return_trip.id,TripStop.active.is_(True),TripStop.stop_type.in_(['boarding','both'])).order_by(TripStop.stop_order).all() if return_trip else [],
        return_drop_stops=TripStop.query.filter(TripStop.trip_id==return_trip.id,TripStop.active.is_(True),TripStop.stop_type.in_(['drop','both'])).order_by(TripStop.stop_order).all() if return_trip else [],
        addon_services=addon_services)

@passenger.route('/tracking/<int:booking_id>')
@role_required('passenger')
def track_booking(booking_id):
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first_or_404()
    if booking.status != 'confirmed' or booking.payment_status != 'paid':
        abort(403)
    if booking.trip.departure > datetime.now() + timedelta(days=2):
        flash('Tracking will be available closer to departure.', 'info')
    return render_template('passenger/tracking.html', booking=booking)


@passenger.route('/tracking/<int:booking_id>/position')
@role_required('passenger')
def tracking_position(booking_id):
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first_or_404()
    if booking.status != 'confirmed' or booking.payment_status != 'paid':
        abort(403)
    trip = booking.trip
    saved = TripLocation.query.filter_by(trip_id=trip.id).first()
    if saved:
        data = {'latitude': saved.latitude, 'longitude': saved.longitude,
                'speed_kmh': saved.speed_kmh, 'status': saved.status,
                'progress': None, 'source': saved.source,
                'updated_at': saved.updated_at.isoformat(timespec='seconds') if saved.updated_at else None}
    else:
        data = simulated_trip_position(trip)
    if not data:
        return {'ok': False, 'message': 'Demo tracking is currently available only for the Salem–Chennai corridor.'}, 404
    return {'ok': True, **data, 'route': f'{trip.route.source} → {trip.route.destination}'}


@operator.route('/trip/<int:trip_id>/location', methods=['POST'])
@role_required('operator')
def update_trip_location(trip_id):
    trip = owned_trip_or_404(trip_id)
    try:
        latitude = float(request.form.get('latitude', ''))
        longitude = float(request.form.get('longitude', ''))
        speed = float(request.form.get('speed_kmh', 0))
    except (TypeError, ValueError):
        return {'ok': False, 'message': 'Enter valid numeric GPS values.'}, 400
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180 and 0 <= speed <= 180):
        return {'ok': False, 'message': 'GPS values are outside allowed ranges.'}, 400
    location = TripLocation.query.filter_by(trip_id=trip.id).first()
    if location is None:
        location = TripLocation(trip_id=trip.id)
        db.session.add(location)
    location.latitude = latitude
    location.longitude = longitude
    location.speed_kmh = speed
    location.status = request.form.get('status', 'Moving')[:30]
    location.source = 'operator'
    location.updated_at = datetime.utcnow()
    db.session.commit()
    return {'ok': True, 'message': 'Trip location updated.', 'source': 'operator'}


@passenger.route('/pay/<int:booking_id>', methods=['GET','POST'])
@role_required('passenger')
def pay(booking_id):
    expire_pending_bookings(); db.session.commit()
    booking=Booking.query.filter_by(id=booking_id,user_id=current_user.id).first_or_404()
    if booking.status!='confirmed' or booking.payment_status=='paid': return redirect(url_for('passenger.booking_detail',booking_id=booking.id))
    if request.method=='POST':
        method=request.form.get('method','Demo UPI')
        if method not in ('Demo UPI','Demo Card','Demo Net Banking','Demo Wallet'): abort(400)
        success=request.form.get('result')=='success'
        payment=Payment(booking_id=booking.id,method=method,reference=ref_code('DEMO'),amount=booking.total,status='success' if success else 'failed')
        db.session.add(payment)
        db.session.add(AuditLog(actor_id=current_user.id,action='payment_' + ('success' if success else 'failed'),detail=f'booking={booking.reference}; amount={booking.total}',category='booking',ip_address=(request.remote_addr or '')[:64],target_type='booking',target_id=str(booking.id)))
        if success:
            booking.payment_status='paid'
            verification=TicketVerification(booking_id=booking.id,token=secrets.token_urlsafe(24)); db.session.add(verification)
            # Snapshot the active commission rule at payment time; later rule edits never
            # change this booking's recorded financial split.
            from .models import CommissionRule, Commission
            operator_id=booking.trip.bus.operator_id; route_id=booking.trip.route_id
            active_rule=(CommissionRule.query.filter_by(active=True,operator_id=operator_id,route_id=route_id).order_by(CommissionRule.created_at.desc()).first()
                or CommissionRule.query.filter_by(active=True,operator_id=operator_id,route_id=None).order_by(CommissionRule.created_at.desc()).first()
                or CommissionRule.query.filter_by(active=True,operator_id=None,route_id=route_id).order_by(CommissionRule.created_at.desc()).first()
                or CommissionRule.query.filter_by(active=True,operator_id=None,route_id=None).order_by(CommissionRule.created_at.desc()).first())
            rate=float(active_rule.percentage) if active_rule else 0.0
            gross=round(float(booking.total),2)
            commission_amount=round(gross*rate/100,2)
            if not Commission.query.filter_by(booking_id=booking.id).first():
                db.session.add(Commission(booking_id=booking.id,operator_id=operator_id,
                    gross_amount=gross,percentage=rate,commission_amount=commission_amount,
                    operator_amount=round(gross-commission_amount,2),
                    rule_name_snapshot=active_rule.name if active_rule else 'No active rule (0%)'))
            points=int(booking.total//100)
            if points: current_user.loyalty_points+=points; db.session.add(LoyaltyTransaction(user_id=current_user.id,points=points,note=f'Booking {booking.reference}'))
            notify(current_user.id,'Payment successful',f'Demo payment recorded for {booking.reference}. No real money was transferred.')
        else:
            booking.payment_status='failed'; notify(current_user.id,'Payment failed',f'Demo payment failed for {booking.reference}. You can retry.')
        db.session.commit(); flash('Demo payment recorded. No real money was transferred.', 'success' if success else 'warning')
        return redirect(url_for('passenger.booking_detail',booking_id=booking.id))
    return render_template('passenger/pay.html',booking=booking)

@passenger.route('/booking/<int:booking_id>')
@role_required('passenger')
def booking_detail(booking_id):
    expire_pending_bookings(); db.session.commit()
    booking=Booking.query.filter_by(id=booking_id,user_id=current_user.id).first_or_404()
    return render_template('passenger/booking.html',booking=booking)

@passenger.route('/cancel/<int:booking_id>', methods=['POST'])
@role_required('passenger')
def cancel(booking_id):
    booking=Booking.query.filter_by(id=booking_id,user_id=current_user.id).first_or_404()
    if booking.status!='confirmed' or booking.trip.departure<=datetime.now(): flash('This booking cannot be cancelled.', 'warning')
    else:
        booking.status='cancelled'; booking.cancelled_at=datetime.utcnow()
        reverse_booking_rewards(booking)
        BookedSeat.query.filter_by(booking_id=booking.id).delete()
        refund=round(booking.total*0.80,2) if booking.payment_status=='paid' else 0
        if refund: db.session.add(Refund(booking_id=booking.id,amount=refund,status='simulated'))
        notify(current_user.id,'Booking cancelled',f'{booking.reference} cancelled. Simulated refund: ₹{refund:.2f}.')
        db.session.commit(); flash('Booking cancelled. Refund status is simulated only.', 'success')
    return redirect(url_for('passenger.booking_detail',booking_id=booking.id))

@passenger.route('/reschedule/<int:booking_id>', methods=['GET', 'POST'])
@role_required('passenger')
def reschedule_booking(booking_id):
    """Allow eligible passengers to reschedule their journey."""
    booking = Booking.query.filter_by(id=booking_id, user_id=current_user.id).first_or_404()
    # Eligibility: confirmed status, paid payment, departure in the future
    if booking.status != 'confirmed' or booking.payment_status != 'paid':
        flash('This booking cannot be rescheduled.', 'warning')
        return redirect(url_for('passenger.booking_detail', booking_id=booking.id))
    if booking.trip.departure <= datetime.utcnow():
        flash('Cannot reschedule a trip that has already departed.', 'warning')
        return redirect(url_for('passenger.booking_detail', booking_id=booking.id))
    # Get all available trips on the same route that have open seats
    from app.models import Trip, SeatHold, BookedSeat
    base_route_trips = Trip.query.join(Bus).filter(
        Bus.active.is_(True),
        Trip.route_id == booking.trip.route_id,
        Trip.departure > datetime.utcnow(),
    ).all()
    # Filter trips that have available seats
    available_trips = []
    for trip in base_route_trips:
        booked_seats = set()
        for bs in BookedSeat.query.filter_by(trip_id=trip.id).all():
            booked_seats.add(bs.seat_no)
        available = 36 - len(booked_seats)
        if available > 0:
            available_trips.append(trip)
    if request.method == 'GET':
        return render_template('passenger/reschedule.html', booking=booking,
                               available_trips=available_trips)
    # POST: process the reschedule request
    new_trip_id = request.form.get('new_trip_id', type=int)
    if not new_trip_id or new_trip_id == booking.trip.id:
        flash('Please select a different trip.', 'warning')
        return redirect(url_for('passenger.reschedule_booking', booking_id=booking.id))
    new_trip = Trip.query.get_or_404(new_trip_id)
    # Check seat availability on the new trip
    new_booked = set()
    for bs in BookedSeat.query.filter_by(trip_id=new_trip.id).all():
        new_booked.add(bs.seat_no)
    selected_seats = ','.join(s.strip().upper() for s in booking.seats.split(','))
    new_available = all(s not in new_booked for s in selected_seats.split(','))
    if not new_available:
        flash('Selected seats are not available on the new trip.', 'warning')
        return redirect(url_for('passenger.reschedule_booking', booking_id=booking.id))
    # Preserve the original booking temporarily, create new booking
    # Reverse loyalty rewards from original booking
    reverse_booking_rewards(booking)
    # Cancel the original booking
    booking.status = 'cancelled'
    booking.cancelled_at = datetime.utcnow()
    # Create a new booking with the same details but new trip
    new_booking = Booking(
        reference=ref_code(), user_id=current_user.id, trip_id=new_trip.id,
        seats=booking.seats, total=booking.total, status='confirmed',
        payment_status='paid', payment_expires_at=datetime.utcnow() + timedelta(minutes=10),
        add_ons=booking.add_ons, coupon_code=booking.coupon_code,
        discount=booking.discount, loyalty_discount=booking.loyalty_discount)
    db.session.add(new_booking)
    db.session.flush()
    # Add booked seats for the new booking
    for seat in selected_seats.split(','):
        db.session.add(BookedSeat(trip_id=new_trip.id, seat_no=seat, booking_id=new_booking.id))
    # Copy stop selections if they exist
    for ss in booking.stop_selections:
        db.session.add(BookingStopSelection(
            booking_id=new_booking.id, direction=ss.direction,
            boarding_name=ss.boarding_name, boarding_landmark=ss.boarding_landmark,
            boarding_charge=ss.boarding_charge, drop_name=ss.drop_name,
            drop_landmark=ss.drop_landmark, drop_charge=ss.drop_charge))
    # Update loyalty
    current_user.loyalty_points += booking.loyalty_discount
    db.session.add(LoyaltyTransaction(user_id=current_user.id, points=-booking.loyalty_discount,
                                        note=f'Reversed for reschedule {booking.reference}'))
    # Notify
    notify(current_user.id, 'Booking rescheduled',
           f'Your booking {booking.reference} has been rescheduled to trip on {new_trip.departure.strftime("%d %b %Y")}.')
    db.session.commit()
    flash('Booking rescheduled successfully. Original booking cancelled; new booking confirmed.', 'success')
    return redirect(url_for('passenger.booking_detail', booking_id=new_booking.id))

@passenger.route('/ticket/<int:booking_id>.pdf')
@role_required('passenger')
def ticket_pdf(booking_id):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    import qrcode
    booking=Booking.query.filter_by(id=booking_id,user_id=current_user.id).first_or_404()
    if booking.payment_status!='paid' or booking.status!='confirmed': abort(403)
    verification=TicketVerification.query.filter_by(booking_id=booking.id).first()
    if not verification: abort(404)
    out=BytesIO(); pdf=canvas.Canvas(out,pagesize=A4); w,h=A4
    pdf.setFillColorRGB(1,1,1); pdf.rect(0,h-95,w,95,fill=1,stroke=0)
    pdf.setStrokeColorRGB(0,0,0); pdf.setLineWidth(2); pdf.line(35,h-95,w-35,h-95)
    pdf.setFillColorRGB(0,0,0); pdf.setFont('Helvetica-Bold',24); pdf.drawString(42,h-58,'BUSVENTURE')
    pdf.setFont('Helvetica',10); pdf.drawString(42,h-77,'YOUR JOURNEY STARTS HERE  |  E-TICKET')
    pdf.setFillColorRGB(.12,.15,.2); pdf.setFont('Helvetica-Bold',16); pdf.drawString(42,h-135,'E-TICKET / BOOKING CONFIRMATION')
    lines=[('Booking reference',booking.reference),('Passenger',booking.user.name),('Route',f'{booking.trip.route.source}  →  {booking.trip.route.destination}'),('Journey date',booking.trip.departure.strftime('%d %b %Y')),('Departure',booking.trip.departure.strftime('%I:%M %p')),('Arrival',booking.trip.arrival.strftime('%I:%M %p')),('Operator',booking.trip.bus.operator.name),('Bus',f'{booking.trip.bus.name} ({booking.trip.bus.number})'),('Seats',booking.seats),('Passenger names',booking.passenger_names or booking.user.name),('Return journey',f"{booking.return_trip.route.source} → {booking.return_trip.route.destination} · {booking.return_trip.departure.strftime('%d %b %Y %I:%M %p')} · Seats {booking.return_seats}" if booking.return_trip else 'Not booked'),('Boarding',booking.trip.route.boarding_point),('Dropping',booking.trip.route.dropping_point),('Return boarding',booking.return_trip.route.boarding_point if booking.return_trip else '—'),('Return dropping',booking.return_trip.route.dropping_point if booking.return_trip else '—'),('Total fare',f'INR {booking.total:.2f}'),('Payment','PAID — DEMO TRANSACTION'),('Status',booking.status.upper())]
    y=h-175
    for label,value in lines:
        pdf.setFont('Helvetica-Bold',10); pdf.drawString(45,y,label); pdf.setFont('Helvetica',10); pdf.drawString(170,y,str(value)[:90]); y-=25
    qr=qrcode.make(url_for('main.verify_ticket',token=verification.token,_external=True)); q=BytesIO(); qr.save(q,format='PNG'); q.seek(0)
    from reportlab.lib.utils import ImageReader
    pdf.drawImage(ImageReader(q),w-155,80,width=105,height=105)
    pdf.setFont('Helvetica',8); pdf.drawString(45,100,'Scan to verify this ticket. Refund and payment statuses are subject to the booking record.')
    pdf.save(); out.seek(0)
    response=make_response(out.read()); response.headers['Content-Type']='application/pdf'; response.headers['Content-Disposition']=f'attachment; filename=BusVenture-{booking.reference}.pdf'; return response

@passenger.route('/notifications')
@role_required('passenger')
def notifications(): return render_template('passenger/notifications.html',items=Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all())

@passenger.route('/notification/<int:item_id>/read', methods=['POST'])
@role_required('passenger')
def mark_read(item_id):
    item=Notification.query.filter_by(id=item_id,user_id=current_user.id).first_or_404(); item.read=True; db.session.commit(); return redirect(url_for('passenger.notifications'))

@passenger.route('/notifications/read-all', methods=['POST'])
@role_required('passenger')
def mark_all_notifications_read():
    Notification.query.filter_by(user_id=current_user.id, read=False).update(
        {'read': True}, synchronize_session=False
    )
    db.session.commit()
    flash('All notifications marked as read.', 'success')
    return redirect(url_for('passenger.notifications'))


@passenger.route('/favourites',methods=['GET','POST'])
@role_required('passenger')
def favourites():
    if request.method=='POST':
        source=request.form.get('source','').strip()[:100]; destination=request.form.get('destination','').strip()[:100]
        if source and destination and not FavouriteRoute.query.filter_by(user_id=current_user.id,source=source,destination=destination).first(): db.session.add(FavouriteRoute(user_id=current_user.id,source=source,destination=destination)); db.session.commit()
        return redirect(url_for('passenger.favourites'))
    return render_template('passenger/favourites.html',items=FavouriteRoute.query.filter_by(user_id=current_user.id).all())

@passenger.route('/complaint',methods=['GET','POST'])
@role_required('passenger')
def complaint():
    if request.method=='POST':
        subject=request.form.get('subject','').strip(); message=request.form.get('message','').strip()
        if subject and message: db.session.add(Complaint(user_id=current_user.id,subject=subject[:140],message=message[:3000])); db.session.commit(); flash('Complaint submitted.', 'success'); return redirect(url_for('passenger.dashboard'))
    return render_template('passenger/complaint.html')

@passenger.route('/review/<int:trip_id>',methods=['POST'])
@role_required('passenger')
def review(trip_id):
    trip=Trip.query.get_or_404(trip_id)
    has_paid=Booking.query.filter_by(user_id=current_user.id,trip_id=trip_id,payment_status='paid').first()
    rating=request.form.get('rating',type=int)
    if not has_paid or not rating or rating not in range(1,6): abort(403)
    existing=Review.query.filter_by(user_id=current_user.id,trip_id=trip_id).first()
    if existing: existing.rating=rating; existing.comment=request.form.get('comment','')[:500]
    else: db.session.add(Review(user_id=current_user.id,trip_id=trip_id,rating=rating,comment=request.form.get('comment','')[:500]))
    db.session.commit(); flash('Thank you for your review.', 'success'); return redirect(url_for('passenger.dashboard'))

@operator.route('/dashboard')
@role_required('operator')
def operator_dashboard():
    bus_ids=[b.id for b in Bus.query.filter_by(operator_id=current_user.id).all()]
    trips=Trip.query.join(Bus).filter(Bus.operator_id==current_user.id).order_by(Trip.departure.desc()).limit(20).all()
    trip_ids=[t.id for t in trips]
    bookings=Booking.query.filter(or_(Booking.trip_id.in_(trip_ids),Booking.return_trip_id.in_(trip_ids))).all() if trip_ids else []
    revenue=sum(p.amount for p in Payment.query.join(Booking).filter(Booking.trip_id.in_(trip_ids),Payment.status=='success').all()) if trip_ids else 0
    booking_counts={tid:Booking.query.filter(or_(Booking.trip_id==tid,Booking.return_trip_id==tid),Booking.status!='cancelled').count() for tid in trip_ids}
    current_trips=[t for t in trips if t.status not in ('completed','cancelled')]
    selected_trip_id=request.args.get('trip_id',type=int)
    selected_trip=next((t for t in current_trips if t.id==selected_trip_id),None) if selected_trip_id else None
    return render_template('operator/dashboard.html',buses=Bus.query.filter_by(operator_id=current_user.id).all(),trips=trips,current_trips=current_trips,bookings=bookings,revenue=revenue,booking_counts=booking_counts,selected_trip=selected_trip,selected_trip_id=selected_trip_id)

@operator.route('/bus',methods=['GET','POST'])
@role_required('operator')
def manage_bus():
    if request.method=='POST':
        layout = request.form.get('seat_layout', '2+2')
        if layout not in ('2+2', '2+1'):
            layout = '2+2'
        bus=Bus(operator_id=current_user.id,name=request.form.get('name','').strip()[:100],number=request.form.get('number','').strip()[:40],bus_type=request.form.get('bus_type','AC Seater')[:40],amenities=request.form.get('amenities','')[:300],seats=max(4,min(60,request.form.get('seats',36,type=int))),seat_layout=layout,make=request.form.get('make','').strip()[:80],model=request.form.get('model','').strip()[:80],manufacturing_year=request.form.get('manufacturing_year',type=int))
        if not bus.name or not bus.number: flash('Bus name and number are required.', 'danger')
        else: db.session.add(bus); db.session.commit(); flash('Bus added.', 'success')
        return redirect(url_for('operator.manage_bus'))
    return render_template('operator/buses.html',buses=Bus.query.filter_by(operator_id=current_user.id).all())


@operator.route('/seat-layout/<int:bus_id>', methods=['GET', 'POST'])
@role_required('operator')
def seat_layout_designer(bus_id):
    """Design, save and load a versioned bus seat-layout geometry.

    Secured by:
      - @role_required('operator') -> login + operator role + approved status
      - bus ownership: bus.operator_id == current_user.id (404 otherwise, no IDOR)
      - Flask-WTF CSRF on the state-changing POST (client sends X-CSRFToken)
    """
    bus = db.session.execute(
        db.select(Bus).where(
            Bus.id == bus_id, Bus.operator_id == current_user.id
        ).with_for_update()
    ).scalar_one_or_none()
    if not bus:
        abort(404)
    ALLOWED_TYPES = {
        'seat', 'driver', 'steering', 'door', 'window', 'aisle', 'exit',
        'sleeper', 'washroom', 'stairs',
    }
    # Component types that occupy solid space and must not overlap each other.
    SOLID_TYPES = {
        'seat', 'driver', 'steering', 'door', 'window', 'exit',
        'sleeper', 'washroom', 'stairs',
    }
    CANVAS_W, CANVAS_H = 800, 600
    MAX_COMPONENTS = 200
    MAX_SEATS = 120  # generous upper bound; individual bus.seats still governs bookings

    if request.method == 'POST':
        payload = request.get_json(force=True, silent=True) or {}
        components = payload.get('components', [])
        grid = payload.get('grid', {
            'rows': 30, 'cols': 40, 'spacing': 20, 'aisle_width': 60,
            'orientation': 'horizontal',
        })
        version = str(payload.get('version', '1.0.0'))[:32]
        name = str(payload.get('name', 'Default Layout'))[:100]
        description = str(payload.get('description', ''))[:200]

        errors = []

        # ---- Grid validation ----
        if not isinstance(grid, dict):
            errors.append('grid must be an object')
        else:
            try:
                grid_rows = int(grid.get('rows', 30))
                grid_cols = int(grid.get('cols', 40))
                grid_spacing = int(grid.get('spacing', 20))
                grid_aisle = int(grid.get('aisle_width', 60))
            except (TypeError, ValueError):
                grid_rows = grid_cols = grid_spacing = grid_aisle = None
                errors.append('grid rows/cols/spacing/aisle_width must be integers')
            grid_orientation = grid.get('orientation', 'horizontal')
            if grid_orientation not in ('horizontal', 'vertical'):
                errors.append('grid orientation must be "horizontal" or "vertical"')
            if grid_rows is not None:
                if not 1 <= grid_rows <= 100:
                    errors.append('grid rows must be between 1 and 100')
                if not 1 <= grid_cols <= 100:
                    errors.append('grid cols must be between 1 and 100')
                if grid_spacing is not None and not 1 <= grid_spacing <= 200:
                    errors.append('grid spacing must be between 1 and 200')
                if grid_aisle is not None and not 0 <= grid_aisle <= 200:
                    errors.append('grid aisle_width must be between 0 and 200')

        # ---- Component validation ----
        if not isinstance(components, list):
            errors.append('components must be a list')
        else:
            if len(components) > MAX_COMPONENTS:
                errors.append(f'too many components (max {MAX_COMPONENTS})')
            seat_count = sum(1 for c in components if isinstance(c, dict) and c.get('type') == 'seat')
            if seat_count > MAX_SEATS:
                errors.append(f'too many seat components (max {MAX_SEATS})')
            seen_ids = set()
            normalized = []  # (x, y, w, h, type, cid) for solid overlap checks
            for idx, comp in enumerate(components):
                if not isinstance(comp, dict):
                    errors.append(f'component {idx}: must be an object')
                    continue
                cid = comp.get('id')
                if not cid or not isinstance(cid, str):
                    errors.append(f'component {idx}: missing id')
                    continue
                if cid in seen_ids:
                    errors.append(f'component {idx}: duplicate id {cid}')
                    continue
                seen_ids.add(cid)
                ctype = comp.get('type')
                if ctype not in ALLOWED_TYPES:
                    errors.append(f'component {cid}: invalid type {ctype!r}')
                    continue
                try:
                    x = float(comp.get('x', 0))
                    y = float(comp.get('y', 0))
                    w = float(comp.get('width', 40))
                    h = float(comp.get('height', 20))
                except (TypeError, ValueError):
                    errors.append(f'component {cid}: invalid geometry values')
                    continue
                if x < 0 or y < 0 or w <= 0 or h <= 0:
                    errors.append(f'component {cid}: geometry must be positive')
                    continue
                if x + w > CANVAS_W or y + h > CANVAS_H:
                    errors.append(f'component {cid}: exceeds canvas bounds')
                    continue
                normalized.append((x, y, w, h, ctype, cid))

        # ---- Overlap / collision validation (solid components only) ----
        if not errors:
            for i in range(len(normalized)):
                xi, yi, wi, hi, ti, idi = normalized[i]
                if ti not in SOLID_TYPES:
                    continue
                for j in range(i + 1, len(normalized)):
                    xj, yj, wj, hj, tj, idj = normalized[j]
                    if tj not in SOLID_TYPES:
                        continue
                    # Bounding-box intersection with a 1px tolerance.
                    if (xi < xj + wj and xi + wi > xj and
                            yi < yj + hj and yi + hi > yj):
                        errors.append(
                            f'component {idi} ({ti}) overlaps component {idj} ({tj})'
                        )
                        break

        if errors:
            return {'ok': False, 'errors': errors}, 400

        # Normalise grid for storage using validated values.
        grid_out = {
            'rows': grid_rows if grid_rows is not None else 30,
            'cols': grid_cols if grid_cols is not None else 40,
            'spacing': grid_spacing if grid_spacing is not None else 20,
            'aisle_width': grid_aisle if grid_aisle is not None else 60,
            'orientation': grid_orientation,
        }

        # Safety rule: a layout change must not invalidate seats already held or
        # booked on active (future) trips for this bus. SeatMap snapshots lock
        # existing trips, so we proactively reject saves that would remove seats
        # still referenced by an active trip's snapshot. For trips without a
        # snapshot yet, inspect BookedSeat and SeatHold records directly so a
        # legacy-to-geometry transition never drops a reserved seat.
        new_seat_ids = seat_ids_from_components(components, grid_out)
        if new_seat_ids:
            active_trips = Trip.query.join(Bus).filter(
                Bus.id == bus.id,
                Trip.status == 'scheduled',
                Trip.departure > datetime.now(),
            ).all()
            for t in active_trips:
                reserved = set()
                sm = SeatMap.query.filter_by(trip_id=t.id).first()
                if sm:
                    try:
                        reserved = set((json.loads(sm.data or '{}') or {}).keys())
                    except (ValueError, TypeError):
                        reserved = set()
                else:
                    # Trip has no snapshot yet: inspect live holds/bookings.
                    reserved |= {x.seat_no for x in BookedSeat.query.filter_by(trip_id=t.id).all()}
                    reserved |= {x.seat_no for x in SeatHold.query.filter_by(trip_id=t.id)
                                 .filter(SeatHold.expires_at > datetime.now()).all()}
                removed = reserved - new_seat_ids
                if removed:
                    errors.append(
                        'Layout change would remove seats '
                        + ', '.join(sorted(removed))
                        + ' still held or booked on active trip '
                        + str(t.id)
                        + '. Complete or cancel those trips before editing the layout.'
                    )
                    break

        if errors:
            return {'ok': False, 'errors': errors}, 400

        # Versioned persistence: deactivate prior active layout, store new one.
        GeometryLayout.query.filter_by(bus_id=bus.id, is_active=True).update(
            {GeometryLayout.is_active: False}
        )
        layout = GeometryLayout(
            bus_id=bus.id,
            version=version,
            name=name,
            description=description,
            data=json.dumps({'components': components, 'grid': grid_out}),
            is_active=True,
        )
        db.session.add(layout)
        db.session.commit()
        return {'ok': True, 'layout_id': layout.id, 'version': layout.version,
                'message': 'Layout saved.'}

    # GET: load the active layout for this bus (if any).
    layout = GeometryLayout.query.filter_by(
        bus_id=bus.id, is_active=True
    ).order_by(GeometryLayout.updated_at.desc()).first()
    layout_data = json.loads(layout.data) if layout and layout.data else {
        'components': [],
        'grid': {'rows': 30, 'cols': 40, 'spacing': 20, 'aisle_width': 60,
                 'orientation': 'horizontal'},
    }
    return render_template('operator/seat_layout.html', bus=bus, layout=layout_data)

@operator.route('/route',methods=['GET','POST'])
@role_required('operator')
def manage_route():
    if request.method=='POST':
        route=BusRoute(operator_id=current_user.id,source=request.form.get('source','').strip()[:100],destination=request.form.get('destination','').strip()[:100],distance_km=request.form.get('distance',0,type=int),boarding_point=request.form.get('boarding','')[:160],dropping_point=request.form.get('dropping','')[:160])
        if not route.source or not route.destination or route.source.lower()==route.destination.lower(): flash('Enter a valid route.', 'danger')
        else: db.session.add(route); db.session.commit(); flash('Route added.', 'success')
        return redirect(url_for('operator.manage_route'))
    return render_template('operator/routes.html',routes=BusRoute.query.filter_by(operator_id=current_user.id).all())

@operator.route('/trip',methods=['GET','POST'])
@role_required('operator')
def manage_trip():
    if request.method=='POST':
        bus=Bus.query.filter_by(id=request.form.get('bus_id',type=int),operator_id=current_user.id).first_or_404()
        route=BusRoute.query.filter_by(id=request.form.get('route_id',type=int),operator_id=current_user.id).first_or_404()
        try:
            departure=datetime.fromisoformat(request.form['departure']); arrival=datetime.fromisoformat(request.form['arrival']); fare=float(request.form['fare'])
            if arrival<=departure or departure<=datetime.now() or fare<=0: raise ValueError()
            db.session.add(Trip(bus_id=bus.id,route_id=route.id,departure=departure,arrival=arrival,fare=fare)); db.session.commit(); flash('Trip published.', 'success')
        except (ValueError,KeyError): flash('Enter valid future trip times and fare.', 'danger')
        return redirect(url_for('operator.manage_trip'))
    return render_template('operator/trips.html',trips=Trip.query.join(Bus).filter(Bus.operator_id==current_user.id).all(),buses=Bus.query.filter_by(operator_id=current_user.id).all(),routes=BusRoute.query.filter_by(operator_id=current_user.id).all(),drivers=Driver.query.filter_by(operator_id=current_user.id,active=True).all())

@operator.route('/trip/<int:trip_id>/stops', methods=['GET', 'POST'])
@role_required('operator')
def manage_trip_stops(trip_id):
    trip = owned_trip_or_404(trip_id)
    if request.method == 'POST':
        action = request.form.get('action', 'add')
        if action in ('delete', 'update'):
            stop = TripStop.query.filter_by(id=request.form.get('stop_id', type=int), trip_id=trip.id, active=True).first_or_404()
            if action == 'delete':
                stop.active = False
                db.session.commit()
                flash('Stop disabled. Existing booking snapshots are unchanged.', 'success')
                return redirect(url_for('operator.manage_trip_stops', trip_id=trip.id))
            name = request.form.get('name', '').strip()[:120]
            landmark = request.form.get('landmark', '').strip()[:180]
            stop_type = request.form.get('stop_type', 'both')
            order = request.form.get('stop_order', type=int)
            charge = request.form.get('extra_charge', type=float)
            if not name or stop_type not in ('boarding', 'drop', 'both') or order is None or order < 1 or charge is None or charge < 0 or charge > 100000:
                flash('Enter a valid stop name, type, order and non-negative charge.', 'danger')
            else:
                stop.name, stop.landmark, stop.stop_type = name, landmark, stop_type
                stop.stop_order, stop.extra_charge = order, round(charge, 2)
                db.session.commit()
                flash('Stop updated. Existing booking snapshots are unchanged.', 'success')
        else:
            name = request.form.get('name', '').strip()[:120]
            landmark = request.form.get('landmark', '').strip()[:180]
            stop_type = request.form.get('stop_type', 'both')
            order = request.form.get('stop_order', type=int)
            charge = request.form.get('extra_charge', type=float)
            if not name or stop_type not in ('boarding', 'drop', 'both') or order is None or order < 1 or charge is None or charge < 0 or charge > 100000:
                flash('Enter a valid stop name, type, order and non-negative charge.', 'danger')
            else:
                db.session.add(TripStop(trip_id=trip.id, name=name, landmark=landmark,
                    stop_type=stop_type, stop_order=order, extra_charge=round(charge, 2)))
                db.session.commit()
                flash('Trip stop added.', 'success')
        return redirect(url_for('operator.manage_trip_stops', trip_id=trip.id))
    stops = TripStop.query.filter_by(trip_id=trip.id, active=True).order_by(TripStop.stop_order, TripStop.id).all()
    return render_template('operator/stops.html', trip=trip, stops=stops)


@operator.route('/trip/<int:trip_id>/cancel',methods=['POST'])
@role_required('operator')
def operator_cancel_trip(trip_id):
    trip=owned_trip_or_404(trip_id); trip.status='cancelled'
    SeatHold.query.filter_by(trip_id=trip.id).delete(synchronize_session=False)
    for booking in Booking.query.filter(or_(Booking.trip_id==trip.id,Booking.return_trip_id==trip.id),Booking.status=='confirmed').all():
        booking.status='cancelled'; booking.cancelled_at=datetime.utcnow(); reverse_booking_rewards(booking); BookedSeat.query.filter_by(booking_id=booking.id).delete()
        refund=booking.total if booking.payment_status=='paid' else 0
        if refund: db.session.add(Refund(booking_id=booking.id,amount=refund,status='simulated'))
        notify(booking.user_id,'Trip cancelled',f'Trip {trip.route.source} to {trip.route.destination} was cancelled by the operator.')
    db.session.add(AuditLog(actor_id=current_user.id,action='operator_trip_cancelled',detail=f'trip={trip.id}',category='booking',ip_address=(request.remote_addr or '')[:64],target_type='trip',target_id=str(trip.id),before_value='scheduled/active',after_value='cancelled'))
    db.session.commit(); flash('Trip cancelled and affected passengers notified.', 'success'); return redirect(url_for('operator.manage_trip'))

@operator.route('/passengers')
@role_required('operator')
def operator_passengers():
    rows=Booking.query.join(Trip,Booking.trip_id==Trip.id).join(Bus).filter(or_(Bus.operator_id==current_user.id,Booking.return_trip_id.in_([t.id for t in Trip.query.join(Bus).filter(Bus.operator_id==current_user.id).all()]))).order_by(Booking.created_at.desc()).all()
    return render_template('operator/passengers.html',bookings=rows)

@admin.route('/dashboard')
@role_required('admin')
def admin_dashboard():
    from .models import FraudAlert, OperatorPayout
    now=datetime.utcnow(); month_start=now.replace(day=1,hour=0,minute=0,second=0,microsecond=0)
    stats={'passengers':User.query.filter_by(role='passenger').count(),'operators':User.query.filter_by(role='operator').count(),'active_operators':User.query.filter_by(role='operator',status='approved').count(),'buses':Bus.query.count(),'trips':Trip.query.count(),'bookings':Booking.query.count(),'revenue_total':db.session.query(func.coalesce(func.sum(Payment.amount),0)).filter(Payment.status=='success').scalar() or 0,'pending_payouts':OperatorPayout.query.filter_by(status='pending').count(),'commission_month':db.session.query(func.coalesce(func.sum(Commission.commission_amount),0)).filter(Commission.created_at>=month_start).scalar() or 0}
    return render_template('admin_pro/dashboard.html',stats=stats,month_label=now.strftime('%B %Y'),pending_operators=User.query.filter_by(role='operator',status='pending').order_by(User.created_at.desc()).limit(8).all(),recent_alerts=FraudAlert.query.filter_by(status='open').order_by(FraudAlert.created_at.desc()).limit(6).all(),recent_logs=AuditLog.query.order_by(AuditLog.created_at.desc()).limit(8).all())

@admin.route('/operator/<int:user_id>/<action>',methods=['POST'])
@role_required('admin')
def operator_action(user_id,action):
    user=User.query.filter_by(id=user_id,role='operator').first_or_404()
    states={'approve':'approved','reject':'rejected','suspend':'suspended','reactivate':'approved'}
    if action not in states: abort(400)
    before_status=user.status; user.status=states[action]; notify(user.id,'Operator account update',f'Your operator account status is now {user.status}.'); db.session.add(AuditLog(actor_id=current_user.id,action=f'operator_{action}',detail=f'user={user.id}',category='operator',ip_address=(request.remote_addr or '')[:64],target_type='user',target_id=str(user.id),before_value=before_status,after_value=states[action])); db.session.commit(); flash('Operator status updated.', 'success'); return redirect(url_for('admin.admin_dashboard'))

@admin.route('/coupon',methods=['POST'])
@role_required('admin')
def create_coupon():
    code=request.form.get('code','').strip().upper()[:40]
    if not code or Coupon.query.filter_by(code=code).first(): flash('Coupon code is missing or already exists.', 'danger')
    else:
        try:
            kind=request.form.get('kind','percent'); value=float(request.form.get('value',0)); minimum=float(request.form.get('min_amount',0)); maximum=float(request.form.get('max_discount',99999))
            usage=int(request.form.get('usage_limit',100)); per_user=int(request.form.get('per_user_limit',1))
            expiry=datetime.fromisoformat(request.form['expires_at']) if request.form.get('expires_at') else None
            if kind not in ('percent','fixed') or value<=0 or (kind=='percent' and value>100) or minimum<0 or maximum<=0 or usage<1 or per_user<1 or (expiry and expiry<=datetime.utcnow()): raise ValueError()
            db.session.add(Coupon(code=code,kind=kind,value=value,min_amount=minimum,max_discount=maximum,usage_limit=usage,per_user_limit=per_user,expires_at=expiry)); db.session.commit(); flash('Coupon created.', 'success')
        except ValueError: flash('Invalid coupon values. Check discount, limits and expiry.', 'danger')
    return redirect(url_for('admin.admin_dashboard'))

@admin.route('/complaint/<int:complaint_id>/close',methods=['POST'])
@role_required('admin')
def close_complaint(complaint_id):
    item=Complaint.query.get_or_404(complaint_id); item.status='closed'; db.session.commit(); return redirect(url_for('admin.admin_dashboard'))

# Phase 3.2: ownership-safe editing and CSV reporting
@operator.route('/bus/<int:bus_id>/edit', methods=['GET', 'POST'])
@role_required('operator')
def edit_bus(bus_id):
    bus = Bus.query.filter_by(id=bus_id, operator_id=current_user.id).first_or_404()
    if request.method == 'POST':
        name=request.form.get('name','').strip(); number=request.form.get('number','').strip()
        seats=request.form.get('seats', type=int)
        if not name or not number or not seats or not 4 <= seats <= 60:
            flash('Enter a bus name, number and seat count from 4 to 60.', 'danger')
        elif seats < max([
            ((int(row.seat_no[:-1])-1) * (3 if bus.seat_layout == '2+1' else 4)
             + ('ABC' if bus.seat_layout == '2+1' else 'ABCD').find(row.seat_no[-1]) + 1)
            for row in BookedSeat.query.join(Trip).filter(Trip.bus_id==bus.id).all()
        ] or [0]):
            flash('Seat count cannot be reduced below an occupied seat number.', 'danger')
        else:
            requested_layout=request.form.get('seat_layout', bus.seat_layout or '2+2')
            if requested_layout not in ('2+2','2+1'):
                requested_layout=bus.seat_layout or '2+2'
            layout_locked=bool(bus.trips)
            bus.name=name[:100]; bus.number=number[:40]; bus.bus_type=request.form.get('bus_type','AC Seater')[:40]
            bus.amenities=request.form.get('amenities','')[:300]; bus.seats=seats; bus.active=request.form.get('active')=='1'
            if not layout_locked:
                bus.seat_layout=requested_layout
            db.session.commit()
            if layout_locked and requested_layout != (bus.seat_layout or '2+2'):
                flash('Bus updated. Seat layout remains unchanged because trips already exist.', 'warning')
            else:
                flash('Bus updated.', 'success')
            return redirect(url_for('operator.manage_bus'))
    return render_template('operator/edit.html', item=bus, kind='bus', layout_locked=bool(bus.trips))


@operator.route('/route/<int:route_id>/edit', methods=['GET', 'POST'])
@role_required('operator')
def edit_route(route_id):
    route=BusRoute.query.filter_by(id=route_id,operator_id=current_user.id).first_or_404()
    if request.method=='POST':
        source=request.form.get('source','').strip(); destination=request.form.get('destination','').strip()
        if not source or not destination or source.casefold()==destination.casefold(): flash('Enter different source and destination cities.','danger')
        elif route.trips and (source.casefold()!=route.source.casefold() or destination.casefold()!=route.destination.casefold()): flash('Source and destination cannot be changed after trips use this route. Update only boarding, dropping and distance.','warning')
        else:
            route.source=source[:100]; route.destination=destination[:100]; route.distance_km=request.form.get('distance',0,type=int)
            route.boarding_point=request.form.get('boarding','')[:160]; route.dropping_point=request.form.get('dropping','')[:160]
            db.session.commit(); flash('Route updated.','success'); return redirect(url_for('operator.manage_route'))
    return render_template('operator/edit.html',item=route,kind='route')


@operator.route('/trip/<int:trip_id>/edit', methods=['GET','POST'])
@role_required('operator')
def edit_trip(trip_id):
    trip=owned_trip_or_404(trip_id)
    if request.method=='POST':
        try:
            departure=datetime.fromisoformat(request.form['departure']); arrival=datetime.fromisoformat(request.form['arrival']); fare=float(request.form['fare'])
            if departure<=datetime.now() or arrival<=departure or fare<=0: raise ValueError()
            trip.departure=departure; trip.arrival=arrival; trip.fare=fare
            db.session.commit(); flash('Trip updated.','success'); return redirect(url_for('operator.manage_trip'))
        except (ValueError,KeyError): flash('Enter valid future times and fare.','danger')
    return render_template('operator/edit.html',item=trip,kind='trip')


@operator.route('/reports.csv')
@role_required('operator')
def operator_export():
    import csv
    out=BytesIO(); import io
    text=io.StringIO(); writer=csv.writer(text)
    writer.writerow(['Booking','Passenger','Route','Departure','Seats','Fare','Payment','Status'])
    rows=Booking.query.join(Trip,Booking.trip_id==Trip.id).join(Bus,Trip.bus_id==Bus.id).filter(Bus.operator_id==current_user.id).order_by(Booking.created_at.desc()).all()
    for b in rows: writer.writerow([csv_safe(x) for x in [b.reference,b.user.name,f'{b.trip.route.source}-{b.trip.route.destination}',b.trip.departure.isoformat(),b.seats,b.total,b.payment_status,b.status]])
    response=make_response(text.getvalue()); response.headers['Content-Type']='text/csv; charset=utf-8'; response.headers['Content-Disposition']='attachment; filename=busventure-operator-report.csv'; return response


@admin.route('/user/<int:user_id>/<action>', methods=['POST'])
@role_required('admin')
def user_action(user_id,action):
    user=User.query.get_or_404(user_id)
    allowed={'activate':'active','suspend':'suspended','reactivate':'active'}
    if user.role=='admin' or action not in allowed: abort(400)
    before_status=user.status; user.status=allowed[action]
    db.session.add(AuditLog(actor_id=current_user.id,action=f'user_{action}',detail=f'user={user.id}',category='security',ip_address=(request.remote_addr or '')[:64],target_type='user',target_id=str(user.id),before_value=before_status,after_value=user.status))
    notify(user.id,'Account status updated',f'Your BusVenture account status is now {user.status}.')
    db.session.commit(); flash('Account status updated.','success'); return redirect(url_for('admin.admin_dashboard'))


@admin.route('/reports.csv')
@role_required('admin')
def admin_export():
    import csv, io
    text=io.StringIO(); writer=csv.writer(text)
    writer.writerow(['Booking','Passenger','Email','Operator','Route','Departure','Seats','Fare','Payment','Status'])
    for b in Booking.query.join(Trip,Booking.trip_id==Trip.id).join(Bus,Trip.bus_id==Bus.id).order_by(Booking.created_at.desc()).all():
        writer.writerow([csv_safe(x) for x in [b.reference,b.user.name,b.user.email,b.trip.bus.operator.name,f'{b.trip.route.source}-{b.trip.route.destination}',b.trip.departure.isoformat(),b.seats,b.total,b.payment_status,b.status]])
    response=make_response(text.getvalue()); response.headers['Content-Type']='text/csv; charset=utf-8'; response.headers['Content-Disposition']='attachment; filename=busventure-admin-report.csv'; return response


@passenger.route('/loyalty')
@role_required('passenger')
def loyalty():
    rows=LoyaltyTransaction.query.filter_by(user_id=current_user.id).order_by(LoyaltyTransaction.created_at.desc()).limit(100).all()
    return render_template('passenger/loyalty.html',rows=rows)


@main.route('/route-map')
def route_map():
    source=request.args.get('from') or 'Salem'; destination=request.args.get('to') or 'Chennai'
    return render_template('route_map.html',source=source,destination=destination)


@admin.route('/record/<kind>/<int:record_id>/<action>', methods=['POST'])
@role_required('admin')
def manage_record(kind, record_id, action):
    if kind == 'bus':
        item=Bus.query.get_or_404(record_id)
        if action not in ('activate','deactivate'): abort(400)
        item.active=(action=='activate')
    elif kind == 'route':
        item=BusRoute.query.get_or_404(record_id)
        if action != 'delete' or item.trips: abort(400)
        db.session.delete(item)
    elif kind == 'coupon':
        item=Coupon.query.get_or_404(record_id)
        if action not in ('activate','deactivate'): abort(400)
        item.active=(action=='activate')
    elif kind == 'trip':
        item=Trip.query.get_or_404(record_id)
        if action != 'cancel': abort(400)
        item.status='cancelled'
        for booking in Booking.query.filter(or_(Booking.trip_id==item.id,Booking.return_trip_id==item.id),Booking.status=='confirmed').all():
            booking.status='cancelled'; booking.cancelled_at=datetime.utcnow(); reverse_booking_rewards(booking); BookedSeat.query.filter_by(booking_id=booking.id).delete()
            if booking.payment_status=='paid': db.session.add(Refund(booking_id=booking.id,amount=booking.total,status='simulated'))
            notify(booking.user_id,'Trip cancelled by administrator',f'{booking.reference} was cancelled. Any refund shown is simulated.')
    elif kind == 'booking':
        item=Booking.query.get_or_404(record_id)
        if action != 'cancel': abort(400)
        if item.status=='confirmed':
            item.status='cancelled'; item.cancelled_at=datetime.utcnow(); reverse_booking_rewards(item); BookedSeat.query.filter_by(booking_id=item.id).delete()
            if item.payment_status=='paid': db.session.add(Refund(booking_id=item.id,amount=round(item.total*.8,2),status='simulated'))
            notify(item.user_id,'Booking cancelled by administrator',f'{item.reference} was cancelled by support.')
    else: abort(404)
    db.session.add(AuditLog(actor_id=current_user.id,action=f'{kind}_{action}',detail=f'id={record_id}',category=('booking' if kind=='booking' else 'operator' if kind in ('bus','trip','route') else 'general'),ip_address=(request.remote_addr or '')[:64],target_type=kind,target_id=str(record_id)))
    db.session.commit(); flash(f'{kind.title()} updated.','success'); return redirect(url_for('admin.admin_dashboard'))

@operator.route('/bus/<int:bus_id>/delete', methods=['POST'])
@role_required('operator')
def delete_bus(bus_id):
    bus=Bus.query.filter_by(id=bus_id,operator_id=current_user.id).first_or_404()
    if Trip.query.filter_by(bus_id=bus.id).first():
        flash('This bus has trip records. Mark it inactive instead of deleting it.','warning')
    else:
        db.session.delete(bus); db.session.commit(); flash('Bus deleted.','success')
    return redirect(url_for('operator.manage_bus'))


@operator.route('/route/<int:route_id>/delete', methods=['POST'])
@role_required('operator')
def delete_route(route_id):
    route=BusRoute.query.filter_by(id=route_id,operator_id=current_user.id).first_or_404()
    if Trip.query.filter_by(route_id=route.id).first():
        flash('This route has trip records and cannot be deleted.','warning')
    else:
        db.session.delete(route); db.session.commit(); flash('Route deleted.','success')
    return redirect(url_for('operator.manage_route'))

@operator.route('/trips.csv')
@role_required('operator')
def operator_trip_export():
    import csv, io
    text=io.StringIO(); writer=csv.writer(text)
    writer.writerow(['Trip ID','Bus','Route','Departure','Seats capacity','Booked seats','Occupancy percent','Fare','Status'])
    trips=Trip.query.join(Bus).filter(Bus.operator_id==current_user.id).order_by(Trip.departure.desc()).all()
    for trip in trips:
        booked=BookedSeat.query.filter_by(trip_id=trip.id).count()
        occupancy=round((booked/trip.bus.seats)*100,1) if trip.bus.seats else 0
        writer.writerow([csv_safe(x) for x in [trip.id,trip.bus.name,f'{trip.route.source}-{trip.route.destination}',trip.departure.isoformat(),trip.bus.seats,booked,occupancy,trip.fare,trip.status]])
    response=make_response(text.getvalue()); response.headers['Content-Type']='text/csv; charset=utf-8'; response.headers['Content-Disposition']='attachment; filename=busventure-trip-occupancy.csv'; return response


@admin.route('/payments.csv')
@role_required('admin')
def admin_payment_export():
    import csv, io
    text=io.StringIO(); writer=csv.writer(text)
    writer.writerow(['Payment reference','Booking','Passenger','Method','Amount','Status','Created'])
    for payment in Payment.query.order_by(Payment.created_at.desc()).all():
        writer.writerow([csv_safe(x) for x in [payment.reference,payment.booking.reference,payment.booking.user.name,payment.method,payment.amount,payment.status,payment.created_at.isoformat()]])
    response=make_response(text.getvalue()); response.headers['Content-Type']='text/csv; charset=utf-8'; response.headers['Content-Disposition']='attachment; filename=busventure-payments.csv'; return response


@admin.route('/refunds.csv')
@role_required('admin')
def admin_refund_export():
    import csv, io
    text=io.StringIO(); writer=csv.writer(text)
    writer.writerow(['Booking','Passenger','Refund amount','Status','Created'])
    for refund in Refund.query.order_by(Refund.created_at.desc()).all():
        writer.writerow([csv_safe(x) for x in [refund.booking.reference,refund.booking.user.name,refund.amount,refund.status,refund.created_at.isoformat()]])
    response=make_response(text.getvalue()); response.headers['Content-Type']='text/csv; charset=utf-8'; response.headers['Content-Disposition']='attachment; filename=busventure-refunds.csv'; return response
