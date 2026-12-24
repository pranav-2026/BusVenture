# BusVenture — Database Schema and ERD

**Status:** Proposed logical schema for implementation; not a claim that these tables already exist.  
**Target:** PostgreSQL, versioned migrations and transactional booking operations.

## 1. Entity relationship diagram

~~~mermaid
erDiagram
  USER ||--o| PASSENGER_PROFILE : has
  USER ||--o{ OPERATOR_MEMBER : joins
  OPERATOR ||--o{ OPERATOR_MEMBER : employs
  OPERATOR ||--o{ BUS : owns
  BUS ||--o{ SEAT_LAYOUT_VERSION : versions
  SEAT_LAYOUT_VERSION ||--o{ SEAT_DEFINITION : contains
  OPERATOR ||--o{ ROUTE : manages
  ROUTE ||--o{ ROUTE_STOP : includes
  STOP ||--o{ ROUTE_STOP : appears_in
  BUS ||--o{ TRIP : assigned_to
  ROUTE ||--o{ TRIP : serves
  SEAT_LAYOUT_VERSION ||--o{ TRIP : snapshots
  TRIP ||--o{ SEAT_HOLD : has
  USER ||--o{ SEAT_HOLD : creates
  TRIP ||--o{ TRIP_SEAT : offers
  SEAT_DEFINITION ||--o{ TRIP_SEAT : inventory_of
  SEAT_HOLD ||--o{ TRIP_SEAT : reserves
  BOOKING ||--o{ TRIP_SEAT : occupies
  TRIP ||--o{ BOOKING : has
  USER ||--o{ BOOKING : places
  BOOKING ||--|{ BOOKING_SEAT : includes
  SEAT_DEFINITION ||--o{ BOOKING_SEAT : identifies
  BOOKING ||--o{ PAYMENT : attempts
  BOOKING ||--o{ BOOKING_EVENT : records
  USER ||--o{ AUDIT_LOG : performs
  USER {
    uuid id PK
    string email UK
    string normalized_phone UK
    string status
    timestamptz created_at
  }
  PASSENGER_PROFILE {
    uuid user_id PK,FK
    string display_name
  }
  OPERATOR {
    uuid id PK
    string legal_name
    string status
  }
  OPERATOR_MEMBER {
    uuid id PK
    uuid operator_id FK
    uuid user_id FK
    string role
  }
  BUS {
    uuid id PK
    uuid operator_id FK
    string registration_number UK
    string status
  }
  SEAT_LAYOUT_VERSION {
    uuid id PK
    uuid bus_id FK
    int version
    string status
    jsonb geometry
  }
  SEAT_DEFINITION {
    uuid id PK
    uuid layout_version_id FK
    string seat_label
    string seat_type
    int row_index
    int column_index
  }
  STOP {
    uuid id PK
    string name
    string locality
  }
  ROUTE {
    uuid id PK
    uuid operator_id FK
    string name
    string status
  }
  ROUTE_STOP {
    uuid route_id PK,FK
    uuid stop_id PK,FK
    int stop_order
  }
  TRIP {
    uuid id PK
    uuid bus_id FK
    uuid route_id FK
    uuid layout_version_id FK
    timestamptz departure_at
    timestamptz arrival_at
    numeric base_fare
    string status
  }
  SEAT_HOLD {
    uuid id PK
    uuid trip_id FK
    uuid user_id FK
    timestamptz expires_at
    string status
  }
  TRIP_SEAT {
    uuid trip_id PK,FK
    uuid seat_definition_id PK,FK
    string status
    uuid hold_id FK
    uuid booking_id FK
    timestamptz updated_at
  }
  BOOKING {
    uuid id PK
    string booking_reference UK
    uuid trip_id FK
    uuid passenger_id FK
    string status
    numeric total_amount
  }
  BOOKING_SEAT {
    uuid id PK
    uuid booking_id FK
    uuid seat_definition_id FK
    string seat_label_snapshot
    numeric fare
  }
  PAYMENT {
    uuid id PK
    uuid booking_id FK
    string provider
    string provider_reference
    string status
    string idempotency_key
  }
  BOOKING_EVENT {
    uuid id PK
    uuid booking_id FK
    string event_type
    jsonb details
  }
  AUDIT_LOG {
    uuid id PK
    uuid actor_user_id FK
    string action
    string target_type
    uuid target_id
    jsonb metadata
  }
~~~

## 2. Core constraints and indexes
- Normalize email/phone before uniqueness checks. A phone is a verified identity only after a successful verification challenge.
- Operator membership unique on (operator_id, user_id); constrain roles to known values.
- Bus registration number unique under a documented normalization policy.
- Layout version unique on (bus_id, version); published versions immutable.
- Seat label and grid position unique within a layout version.
- Route stop order unique within a route.
- Index trips by route, departure time and status.
- Index SEAT_HOLD by trip, expiry and status.
- Index TRIP_SEAT by status, hold_id and booking_id.
- TRIP_SEAT is the authoritative seat inventory/lock table: one row per (trip, seat definition) in the trip's published layout version. Its primary key prevents double-booking at the row level; status transitions (AVAILABLE -> HELD -> BOOKED -> RELEASED) are atomic and audited. At most one of hold_id/booking_id is active per row.
- Enforce database-level constraints for active inventory: a TRIP_SEAT row is HELD or BOOKED by at most one hold/booking, and a booking seat is unique per (booking_id, seat_definition_id). Application-only availability checks are insufficient; database constraints and transactions must enforce invariants.
- Booking references are unique. Payment idempotency keys are unique per (provider, idempotency_key), and provider references are unique per (provider, provider_reference).
- Use deliberate foreign-key delete behaviour; never cascade-delete confirmed booking history.

## 3. Booking transaction model
1. Begin transaction and lock/claim the TRIP_SEAT rows for the requested seats (`SELECT ... FOR UPDATE`).
2. Expire stale holds: mark expired SEAT_HOLD rows RELEASED and their TRIP_SEAT rows AVAILABLE.
3. Verify the trip is bookable and each TRIP_SEAT.seat_definition_id belongs to the trip's exact published layout version (join through SEAT_DEFINITION.layout_version_id).
4. Verify each TRIP_SEAT row is AVAILABLE (not held by another hold or booked); return a conflict otherwise.
5. Create the hold with server-generated expiry and idempotency key, and mark its TRIP_SEAT rows HELD with hold_id.
6. Convert the valid hold to booking atomically: insert BOOKING/BOOKING_SEAT snapshots, mark TRIP_SEAT rows BOOKED with booking_id, and record the state transition.
7. On expiry/cancellation, release inventory: mark the hold RELEASED, set its TRIP_SEAT rows AVAILABLE, and insert an audited state transition/BOOKING_EVENT.

TRIP_SEAT is the source of truth for availability. SEAT_HOLD and BOOKING remain lifecycle records, and BOOKING_SEAT retains per-seat fare/label snapshots. A hold expiry or cancellation must release TRIP_SEAT rows atomically with the hold status update.

Application-only availability checks are insufficient; database constraints and transactions must enforce invariants.

## 4. Layout version and history
A trip references one published layout version. Booking seats retain a seat-label snapshot so history remains stable after later versions rename or reposition seats. Publishing a new version requires checking affected trips and reservations.

## 5. Migration requirements
Use additive, versioned SQL migrations with forward-recovery notes. Test fresh creation and upgrades. Never drop or rewrite booking, hold, seat-label or user data without explicit approval and a reviewed migration plan. Keep production migrations outside agent authority.
