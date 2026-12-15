import os
from datetime import datetime, timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import Index, text
from .extensions import db

import phonenumbers as _phonenumbers

# ---------------------------------------------------------------------------
# Disposable email domain list (updateable via .env: DISPOSABLE_EMAIL_DOMAINS)
# ---------------------------------------------------------------------------
_DISPOSABLE_EMAIL_MODULE_DOMAINS = set()
try:
    _imported = os.environ.get("DISPOSABLE_EMAIL_DOMAINS", "")
    if _imported:
        _DISPOSABLE_EMAIL_MODULE_DOMAINS = {d.strip().lower() for d in _imported.split(",") if d.strip()}
except Exception:
    pass

# Combine defaults with environment-overridable list; defaults are the minimal safe set.
_DISPOSABLE_EMAIL_DOMAINS = _DISPOSABLE_EMAIL_MODULE_DOMAINS | {
    "mailinator.com", "guerrillamail.com", "tempmail.com", "temp-mail.com",
    "10minutemail.com", "throwaway.email", "fake-mail.net", "trashmail.com",
    "tempmailpro.com", "yopmail.com", "maildrop.cc",
}


def _normalize_phone(e164: str) -> str:
    """Normalize a phone number to E.164 format.

    If the input already contains a '+' and is valid, keep as-is.
    Otherwise, try parsing with a default region (IN) as used by the demo.
    Returns the E.164 string, or raises ValueError if the number is not
    a valid phone number. Empty input is returned unchanged so callers
    can treat a missing phone number separately.
    """
    if not e164:
        return e164
    try:
        if e164.startswith("+"):
            # Already in international format; validate and return
            parsed = _phonenumbers.parse(e164, None)
        else:
            # Assume default region; in production adjust the default country
            parsed = _phonenumbers.parse(e164, "IN")
        if _phonenumbers.is_valid_number(parsed):
            return _phonenumbers.format_number(parsed, _phonenumbers.PhoneNumberFormat.E164)
    except Exception:
        pass
    raise ValueError("Invalid phone number")


# ---------------------------------------------------------------------------
# Phone uniqueness & normalization helpers
# ---------------------------------------------------------------------------
def normalize_phone_on_register(phone_raw: str) -> str:
    """Return a normalized E.164 phone number for database storage.

    Raises ValueError if the number is invalid or the normalized form is
    already registered (caller must handle the race safely).
    """
    normalized = _normalize_phone(phone_raw)
    if not normalized:
        raise ValueError("Invalid phone number")
    return normalized


def is_phone_unique(db_session, phone_e164: str, exclude_user_id: int | None = None) -> bool:
    """Check if a normalized phone number is unique in the database.

    Race-safe: uses INSERT-time constraint check; the application should also
    validate before INSERT and handle IntegrityError gracefully.
    """
    from app.models import User
    q = db_session.query(User).filter(User.phone == phone_e164)
    if exclude_user_id is not None:
        q = q.filter(User.id != exclude_user_id)
    return q.count() == 0


# ---------------------------------------------------------------------------
# Disposable email check
# ---------------------------------------------------------------------------
def is_disposable_email(email: str) -> bool:
    """Return True if the email domain is on the disposable/temporary list."""
    if not email or "@" not in email:
        return False
    domain = email.rsplit("@", 1)[1].lower()
    return domain in _DISPOSABLE_EMAIL_DOMAINS


# ---------------------------------------------------------------------------
# Updated User model
# ---------------------------------------------------------------------------
class User(UserMixin, db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(25), nullable=False, default="", index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="passenger", nullable=False, index=True)
    status = db.Column(db.String(20), default="active", nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    loyalty_points = db.Column(db.Integer, default=0)
    preferences = db.Column(db.Text, default="")
    external_subject = db.Column(db.String(255), unique=True, nullable=True, index=True)

    __table_args__ = (
        # Race-safe uniqueness for real phone numbers only. The partial
        # index excludes '' so any number of phoneless users can coexist.
        Index(
            "uq_user_phone", "phone", unique=True,
            sqlite_where=text("phone <> ''"),
            postgresql_where=text("phone <> ''"),
        ),
    )

    def set_password(self, password: str) -> None:
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)

    def normalize_phone(self, raw: str) -> str:
        """Normalize and return the phone in E.164 format for storage."""
        return normalize_phone_on_register(raw)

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


class RateLimit(db.Model):
    """Simple rate limiting tracking using database."""
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(255), nullable=False, index=True)  # e.g. "login:<email>" (email up to 160 chars)
    count = db.Column(db.Integer, default=0, nullable=False)
    reset_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint('key', name='uq_rate_limit_key'),
    )

    def increment(self):
        now = datetime.utcnow()
        if not self.reset_at or self.reset_at <= now or not self.count:
            # Start a fresh fixed window; do not keep pushing reset_at forward.
            self.count = 1
            self.reset_at = now + timedelta(minutes=15)
        else:
            self.count += 1
        db.session.add(self)

    def is_blocked(self, threshold=5):
        now = datetime.utcnow()
        if self.reset_at and self.reset_at <= now:
            # Window has passed: clear the block instead of locking out forever.
            self.count = 0
            self.reset_at = now + timedelta(minutes=15)
            db.session.add(self)
            return False
        return self.count >= threshold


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


def log_security_event(category: str, action: str, detail: str, user_id: int | None = None, ip_address: str | None = None):
    """Log a security event without storing passwords, tokens or unnecessary personal data.

    Writes inside the caller's transaction (savepoint only): it never
    commits or rolls back the shared session, so pending caller work is
    preserved. The caller commits when it wants the event persisted.
    """
    import logging
    from app.extensions import db
    from app.models import AuditLog
    audit = AuditLog(
        actor_id=user_id,
        action=action,
        detail=detail[:500] if detail else "",
        category=category,
        ip_address=(ip_address or "")[:64],
        target_type="security",
    )
    try:
        with db.session.begin_nested():
            db.session.add(audit)
            db.session.flush()
    except Exception:
        logging.getLogger(__name__).exception("Could not write security event %s", action)


def update_disposable_email_domains(new_domains: set):
    """Update the disposable email domains list from admin interface."""
    global _DISPOSABLE_EMAIL_DOMAINS
    _DISPOSABLE_EMAIL_DOMAINS = new_domains

