from datetime import datetime, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .extensions import db

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(25), default='')
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default='passenger', nullable=False, index=True)
    status = db.Column(db.String(20), default='active', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    loyalty_points = db.Column(db.Integer, default=0)
    preferences = db.Column(db.Text, default='')
    external_subject = db.Column(db.String(255), unique=True, nullable=True, index=True)
    def set_password(self, password): self.password_hash = generate_password_hash(password)
    def check_password(self, password): return check_password_hash(self.password_hash, password)

class Bus(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    number = db.Column(db.String(40), nullable=False)
    bus_type = db.Column(db.String(40), default='AC Seater')
    amenities = db.Column(db.String(300), default='')
    seats = db.Column(db.Integer, default=36)
    seat_layout = db.Column(db.String(20), default='2+2')
    active = db.Column(db.Boolean, default=True)
    make = db.Column(db.String(80), default='')
    model = db.Column(db.String(80), default='')
    manufacturing_year = db.Column(db.Integer)
    vehicle_status = db.Column(db.String(24), default='active', nullable=False)
    insurance_expiry = db.Column(db.Date)
    fitness_expiry = db.Column(db.Date)
    permit_expiry = db.Column(db.Date)
    ladies_seats = db.Column(db.Text, default='')
    operator = db.relationship('User', backref='buses')

class BusRoute(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    source = db.Column(db.String(100), nullable=False, index=True)
    destination = db.Column(db.String(100), nullable=False, index=True)
    distance_km = db.Column(db.Integer, default=0)
    boarding_point = db.Column(db.String(160), default='Main Bus Stop')
    dropping_point = db.Column(db.String(160), default='Central Bus Stop')
    operator = db.relationship('User', backref='routes')

class Trip(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False, index=True)
    route_id = db.Column(db.Integer, db.ForeignKey('bus_route.id'), nullable=False, index=True)
    departure = db.Column(db.DateTime, nullable=False, index=True)
    arrival = db.Column(db.DateTime, nullable=False)
    fare = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='scheduled', index=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=True, index=True)
    driver = db.relationship('Driver', foreign_keys=[driver_id], backref='assigned_trips')
    bus = db.relationship('Bus', backref='trips')
    route = db.relationship('BusRoute', backref='trips')

class SeatHold(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False, index=True)
    seat_no = db.Column(db.String(8), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False, index=True)
    __table_args__ = (db.UniqueConstraint('trip_id','seat_no', name='uq_hold_trip_seat'),)

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    reference = db.Column(db.String(24), unique=True, nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False, index=True)
    return_trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=True, index=True)
    seats = db.Column(db.String(200), nullable=False)
    return_seats = db.Column(db.String(200), default='')
    loyalty_discount = db.Column(db.Float, default=0)
    payment_expires_at = db.Column(db.DateTime, nullable=True, index=True)
    add_ons = db.Column(db.Text, default='')
    passenger_names = db.Column(db.Text, default='')
    total = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default='confirmed', index=True)
    payment_status = db.Column(db.String(20), default='pending')
    coupon_code = db.Column(db.String(40), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    cancelled_at = db.Column(db.DateTime)
    user = db.relationship('User', backref='bookings')
    trip = db.relationship('Trip', foreign_keys=[trip_id], backref='bookings')
    return_trip = db.relationship('Trip', foreign_keys=[return_trip_id])

class Payment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False, index=True)
    method = db.Column(db.String(30), nullable=False)
    reference = db.Column(db.String(40), unique=True, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    booking = db.relationship('Booking', backref='payments')

class Refund(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default='simulated')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    booking = db.relationship('Booking', backref='refunds')

class Coupon(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), unique=True, nullable=False)
    kind = db.Column(db.String(12), default='percent')
    value = db.Column(db.Float, nullable=False)
    min_amount = db.Column(db.Float, default=0)
    max_discount = db.Column(db.Float, default=100000)
    usage_limit = db.Column(db.Integer, default=100)
    per_user_limit = db.Column(db.Integer, default=1)
    starts_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    active = db.Column(db.Boolean, default=True)

class CouponUse(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    coupon_id = db.Column(db.Integer, db.ForeignKey('coupon.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False)
    __table_args__ = (db.UniqueConstraint('coupon_id','booking_id'),)

class LoyaltyTransaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    points = db.Column(db.Integer, nullable=False)
    note = db.Column(db.String(160), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    read = db.Column(db.Boolean, default=False)
    event = db.Column(db.String(60), default='general')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    comment = db.Column(db.String(500), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('user_id','trip_id'),)

class FavouriteRoute(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    source = db.Column(db.String(100), nullable=False)
    destination = db.Column(db.String(100), nullable=False)
    __table_args__ = (db.UniqueConstraint('user_id','source','destination'),)

class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subject = db.Column(db.String(140), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default='open')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class TicketVerification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False, unique=True)
    token = db.Column(db.String(64), unique=True, nullable=False)

class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    action = db.Column(db.String(120), nullable=False)
    detail = db.Column(db.String(500), default='')
    category = db.Column(db.String(30), nullable=False, default='general', index=True)
    ip_address = db.Column(db.String(64), default='')
    target_type = db.Column(db.String(40), default='')
    target_id = db.Column(db.String(64), default='')
    before_value = db.Column(db.Text, default='')
    after_value = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

class BookedSeat(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False, index=True)
    seat_no = db.Column(db.String(8), nullable=False)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False, index=True)
    passenger_gender = db.Column(db.String(12), default='unspecified')
    __table_args__ = (db.UniqueConstraint('trip_id','seat_no', name='uq_booked_trip_seat'),)


class TripLocation(db.Model):
    """Latest GPS-ready position for a trip; source is simulated or operator/device."""
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False, unique=True, index=True)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    speed_kmh = db.Column(db.Float, default=0)
    status = db.Column(db.String(30), default='On time')
    source = db.Column(db.String(20), default='simulated')
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    trip = db.relationship('Trip', backref=db.backref('latest_location', uselist=False))


class PassengerProfile(db.Model):
    """Saved traveller profile owned by one passenger account."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(12), default='unspecified', nullable=False)
    phone = db.Column(db.String(25), default='')
    seat_preference = db.Column(db.String(20), default='any', nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    user = db.relationship('User', backref='passenger_profiles')

class BookingTraveller(db.Model):
    """Immutable traveller snapshot attached to a booking."""
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False, index=True)
    profile_id = db.Column(db.Integer, db.ForeignKey('passenger_profile.id'), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(12), default='unspecified')
    seat_no = db.Column(db.String(8), nullable=False)
    seat_preference = db.Column(db.String(20), default='any')
    booking = db.relationship('Booking', backref='travellers')


class TripStop(db.Model):
    """Operator-configured boarding/drop stop. Charges are per passenger."""
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    landmark = db.Column(db.String(180), default='')
    stop_type = db.Column(db.String(12), nullable=False)  # boarding, drop, or both
    stop_order = db.Column(db.Integer, nullable=False, default=1)
    extra_charge = db.Column(db.Float, nullable=False, default=0)
    active = db.Column(db.Boolean, nullable=False, default=True)
    trip = db.relationship('Trip', backref=db.backref('stops', lazy='dynamic', cascade='all, delete-orphan'))


class BookingStopSelection(db.Model):
    """Immutable stop and charge snapshot for a booking direction."""
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False, index=True)
    direction = db.Column(db.String(8), nullable=False, default='outbound')
    boarding_name = db.Column(db.String(120), nullable=False)
    boarding_landmark = db.Column(db.String(180), default='')
    boarding_charge = db.Column(db.Float, nullable=False, default=0)
    drop_name = db.Column(db.String(120), nullable=False)
    drop_landmark = db.Column(db.String(180), default='')
    drop_charge = db.Column(db.Float, nullable=False, default=0)
    booking = db.relationship('Booking', backref=db.backref('stop_selections', cascade='all, delete-orphan'))
    __table_args__ = (db.UniqueConstraint('booking_id', 'direction', name='uq_booking_stop_direction'),)


# ---------------- Stage 8: Operator Pro extensions ----------------
class Driver(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(25), nullable=False, default='')
    licence_number = db.Column(db.String(80), default='')
    licence_type = db.Column(db.String(40), default='')
    licence_expiry = db.Column(db.Date)
    active = db.Column(db.Boolean, nullable=False, default=True)
    notes = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    operator = db.relationship('User', backref=db.backref('drivers', lazy=True, cascade='all, delete-orphan'))

class RouteStop(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    route_id = db.Column(db.Integer, db.ForeignKey('bus_route.id'), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    landmark = db.Column(db.String(180), default='')
    stop_order = db.Column(db.Integer, nullable=False, default=1)
    boarding_allowed = db.Column(db.Boolean, default=True, nullable=False)
    dropping_allowed = db.Column(db.Boolean, default=True, nullable=False)
    route = db.relationship('BusRoute', backref=db.backref('ordered_stops', lazy=True, cascade='all, delete-orphan', order_by='RouteStop.stop_order'))

class VehiclePhoto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False, index=True)
    filename = db.Column(db.String(255), nullable=False)
    caption = db.Column(db.String(160), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    bus = db.relationship('Bus', backref=db.backref('photos', lazy=True, cascade='all, delete-orphan'))



class GeometryLayout(db.Model):
    """Versioned seat layout geometry for B2 drag-and-drop designer."""
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False, index=True)
    version = db.Column(db.String(32), nullable=False, default='1.0.0')
    name = db.Column(db.String(100), nullable=False, default='Default Layout')
    description = db.Column(db.String(200), default='')
    # JSON data stores: components={id: {type, x, y, width, height, properties}}, grid={rows, cols, spacing, aisle_width, orientation}
    data = db.Column(db.Text, nullable=False, default='{}')
    # Old seat_layout preserved for backward compatibility
    # legacy_seat_layout = db.Column(db.String(20), default='2+2')  # kept as read-only historical
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    # Soft delete flag - layout locked when trips exist
    is_active = db.Column(db.Boolean, default=True)
    
    bus = db.relationship('Bus', backref=db.backref('geometry_layouts', lazy=True, cascade='all, delete-orphan'))


class SeatMap(db.Model):
    """Immutable snapshot of valid seat IDs for a trip, derived from the bus layout.

    A SeatMap is created the first time a trip is held or booked. It snapshots the
    valid seat IDs (e.g. 1A, 1B, 2A) from either the bus's active GeometryLayout or
    the legacy Bus.seat_layout column. Once created it never changes, so operator
    layout edits can never invalidate seats already held or booked on existing trips.
    """
    __tablename__ = 'seat_map'
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False, index=True, unique=True)
    source = db.Column(db.String(20), nullable=False, default='legacy')  # 'legacy' or 'geometry'
    version = db.Column(db.String(32), nullable=False, default='2+2')    # seat_layout or geometry version
    # JSON: {seat_id: {row, col, component_id, type, x, y, width, height}}
    data = db.Column(db.Text, nullable=False, default='{}')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    trip = db.relationship('Trip', backref=db.backref('seat_map', uselist=False))


class VehicleDocument(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False, index=True)
    document_type = db.Column(db.String(40), nullable=False)
    reference_number = db.Column(db.String(100), default='')
    expiry_date = db.Column(db.Date)
    notes = db.Column(db.String(300), default='')

class VehicleMaintenance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False, index=True)
    service_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(300), nullable=False)
    cost = db.Column(db.Float, nullable=False, default=0)
    odometer_km = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class DriverShift(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'), nullable=False, index=True)
    starts_at = db.Column(db.DateTime, nullable=False)
    ends_at = db.Column(db.DateTime)
    rest_minutes = db.Column(db.Integer, default=0)
    notes = db.Column(db.String(300), default='')

class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=True, index=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=True, index=True)
    category = db.Column(db.String(30), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    expense_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(300), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class CommissionRule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, default='Default commission')
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True, index=True)
    route_id = db.Column(db.Integer, db.ForeignKey('bus_route.id'), nullable=True, index=True)
    percentage = db.Column(db.Float, nullable=False, default=10)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Commission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False, unique=True, index=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    gross_amount = db.Column(db.Float, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    commission_amount = db.Column(db.Float, nullable=False)
    operator_amount = db.Column(db.Float, nullable=False)
    rule_name_snapshot = db.Column(db.String(100), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    booking = db.relationship('Booking', backref=db.backref('commission_record', uselist=False))

class OperatorPayout(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    operator_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    amount = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default='pending')
    reference = db.Column(db.String(80), default='')
    notes = db.Column(db.String(300), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime)

class RefundRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    reason = db.Column(db.String(300), default='')
    status = db.Column(db.String(20), nullable=False, default='pending')
    admin_note = db.Column(db.String(300), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)

class TripVerification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False, index=True)
    action = db.Column(db.String(20), nullable=False)  # start or complete
    verified_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    note = db.Column(db.String(300), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class NotificationLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    channel = db.Column(db.String(20), nullable=False, default='in_app')
    event = db.Column(db.String(60), nullable=False)
    message = db.Column(db.String(500), nullable=False)
    delivery_status = db.Column(db.String(20), nullable=False, default='logged')
    simulated = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ---------------- Stage 9: Admin Pro / Business Intelligence ----------------
class FraudAlert(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(40), nullable=False, index=True)
    severity = db.Column(db.String(12), nullable=False, default='medium', index=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.String(700), nullable=False)
    related_user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True, index=True)
    related_booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=True, index=True)
    status = db.Column(db.String(20), nullable=False, default='open', index=True)
    reviewed_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    resolution_note = db.Column(db.String(500), default='')
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    reviewed_at = db.Column(db.DateTime)
    related_user = db.relationship('User', foreign_keys=[related_user_id])

class PlatformSetting(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    value = db.Column(db.Text, nullable=False, default='')
    updated_by = db.Column(db.Integer, db.ForeignKey('user.id'))
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
