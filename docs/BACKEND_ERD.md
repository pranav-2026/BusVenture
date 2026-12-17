# BusVenture — Backend ERD and Schema Reference

**Status:** Model-derived baseline, not a migration specification.  
**Source inspected:** `app/models.py` on `main`, 17 December 2026.

This document describes the SQLAlchemy model layer as observed. Confirm actual deployed Neon schema and migration history separately. The diagram is intentionally logical and omits some scalar columns for readability. It must be updated whenever models or migrations change.

## 1. Logical entity relationship diagram

```mermaid
erDiagram
  USER ||--o{ BUS : operates
  USER ||--o{ BUS_ROUTE : owns
  BUS ||--o{ TRIP : serves
  BUS_ROUTE ||--o{ TRIP : defines
  TRIP ||--o{ BOOKING : receives
  USER ||--o{ BOOKING : places
  BOOKING ||--o{ BOOKED_SEAT : reserves
  TRIP ||--o{ BOOKED_SEAT : contains
  USER ||--o{ SEAT_HOLD : holds
  TRIP ||--o{ SEAT_HOLD : has
  USER ||--o{ PASSENGER_PROFILE : owns
  BOOKING ||--o{ BOOKING_TRAVELLER : snapshots
  BOOKING ||--o{ BOOKING_STOP_SELECTION : snapshots
  TRIP ||--o{ TRIP_STOP : offers
  BUS_ROUTE ||--o{ ROUTE_STOP : orders
  BUS ||--o{ VEHICLE_PHOTO : stores
  BUS ||--o{ VEHICLE_DOCUMENT : tracks
  BUS ||--o{ VEHICLE_MAINTENANCE : records
  USER ||--o{ DRIVER : employs
  DRIVER ||--o{ DRIVER_SHIFT : schedules
  USER ||--o{ EXPENSE : records
  BOOKING ||--o| COMMISSION : calculates
  USER ||--o{ COMMISSION : operator
  USER ||--o{ NOTIFICATION_LOG : receives
  USER ||--o{ AUDIT_LOG : acts
  BOOKING ||--o{ REFUND_REQUEST : requests
  USER ||--o{ FRAUD_ALERT : related_user
```

## 2. Core entities observed

| Entity/model | Purpose | Important integrity notes |
|---|---|---|
| User | Account identity, role/status, external subject, loyalty | Unique email and nullable unique external subject; roles must be server-controlled |
| Bus | Operator-owned vehicle and current seat-layout attributes | Foreign key to operator; layout changes must not invalidate trips/bookings |
| BusRoute | Operator-owned source/destination route | Operator ownership required |
| Trip | Scheduled service for a bus/route | Referenced by bookings, holds, stops and operational records |
| Booking | Passenger's trip reservation and state/fare data | Must preserve seat and payment-state invariants |
| BookedSeat | Seat allocation for a booking/trip | Unique constraint on (trip_id, seat_no) |
| SeatHold | Temporary passenger seat reservation | Expiry and conflict rules must be transaction-safe |
| PassengerProfile | Saved traveller owned by passenger | Ownership checks required |
| BookingTraveller | Immutable traveller snapshot | Retain booking-time name/age/gender/seat values |
| TripStop | Trip-level boarding/drop options | Booking stop selections snapshot names and charges |
| BookingStopSelection | Booking's outbound/return stop snapshot | Unique (booking_id, direction) |
| RouteStop | Ordered reusable route stops | Parent route ownership |
| Driver / DriverShift | Operator driver and shift records | Operator ownership and valid time ranges |
| VehiclePhoto / VehicleDocument / VehicleMaintenance | Vehicle media and compliance/maintenance metadata | Bus ownership and private object access |
| Expense | Operator expense, optionally linked to bus/trip | Operator ownership and valid amounts |
| CommissionRule / Commission | Commission policy and booking-time calculation snapshot | Historical commission values should not be rewritten |
| OperatorPayout / RefundRequest | Administrative payout/refund workflow records | Status records do not imply real money movement |
| NotificationLog | Notification event/delivery record | Current channels may be simulated/in-app |
| AuditLog | Actor/action/category/target and selected before/after data | Avoid secrets and unnecessary personal data |
| FraudAlert | Rule-based review signal | Alert is not proof of fraud |
| PlatformSetting | Key/value platform setting | Unique key; admin authorization for changes |
| Review / FavouriteRoute / Complaint / TicketVerification / TripLocation | Passenger feedback, saved routes, complaints, ticket verification and latest trip location | Enforce ownership and unique/token constraints |

## 3. Important constraints and snapshots

- `User.email` is unique; `User.external_subject` is nullable and unique.
- `BookedSeat` enforces unique `(trip_id, seat_no)`.
- `FavouriteRoute` enforces unique `(user_id, source, destination)`.
- `Review` enforces unique `(user_id, trip_id)`.
- `TicketVerification` has unique booking and token.
- `BookingStopSelection` enforces unique `(booking_id, direction)`.
- Booking traveller and stop selections preserve booking-time snapshots.
- Commission records preserve booking-time rule/amount snapshots.

## 4. B2 seat-layout schema extension — design requirements, not existing schema claims

The current model baseline exposes bus-level `seats` and `seat_layout` attributes; it does not establish a complete persisted geometric editor schema. Any proposed extension must explicitly define:
- versioned layout ownership and bus association;
- normalized canvas dimensions and orientation;
- typed components with stable IDs and geometry;
- stable bookable seat keys and display labels;
- uniqueness and bounds/overlap validation;
- association between trip inventory and the layout snapshot used for that trip;
- compatibility mapping for existing seat labels, bookings and active holds.

Do not assume a proposed table or column exists until a reviewed migration is merged and applied. A schema change must preserve historical seat references and be tested with realistic legacy records.

## 5. Database operational cautions

The model file is not proof of the live production schema. Inspect the exact Neon branch, migration history and environment before any schema operation. Keep development and production branches separate. Never reset, import, migrate or modify production without explicit owner approval.
