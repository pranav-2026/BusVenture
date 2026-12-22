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
    string provider_reference
    string status
    string idempotency_key UK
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
- Index active holds by trip, expiry and status.
- Enforce database-level uniqueness for active confirmed inventory by (trip_id, seat identity). A dedicated trip-seat inventory table may be used to make this constraint robust.
- Booking references and provider-scoped payment idempotency keys are unique.
- Use deliberate foreign-key delete behaviour; never cascade-delete confirmed booking history.

## 3. Booking transaction model
1. Begin transaction and atomically lock/claim requested trip-seat inventory.
2. Expire stale holds for the requested inventory.
3. Verify trip is bookable and each seat belongs to the trip's exact published layout version.
4. Verify no active confirmed booking or unexpired hold by another user.
5. Create hold with server-generated expiry and idempotency key.
6. Convert a valid hold to booking atomically.
7. On expiry/cancellation, release inventory through an audited state transition.

Application-only availability checks are insufficient; database constraints and transactions must enforce invariants.

## 4. Layout version and history
A trip references one published layout version. Booking seats retain a seat-label snapshot so history remains stable after later versions rename or reposition seats. Publishing a new version requires checking affected trips and reservations.

## 5. Migration requirements
Use additive, versioned SQL migrations with forward-recovery notes. Test fresh creation and upgrades. Never drop or rewrite booking, hold, seat-label or user data without explicit approval and a reviewed migration plan. Keep production migrations outside agent authority.
