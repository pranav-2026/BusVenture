# B2 Schema Migration: seat_map table (Geometry Layout → Passenger Booking Integration)

## Overview

This document describes the additive schema change introduced by PR #45 (Segment B2 — seat-layout designer → passenger seat map integration).

**New table:** `seat_map`

**Purpose:** Stores an immutable snapshot of valid seat IDs for each trip, derived from the bus's layout (either the operator's custom GeometryLayout or the legacy `Bus.seat_layout` column). The snapshot is created the first time a trip is held or booked and never changes afterwards, guaranteeing that operator layout edits can never invalidate seats already held or booked.

**This is an additive change.** It creates a new table only. It does not alter, drop, or migrate any existing table or data. The legacy `Bus.seat_layout` column (`2+2` / `2+1`), `SeatHold`, `BookedSeat`, `Booking`, and all existing booking/seat-hold records are untouched.

## How it works

1. **Seat ID generation from GeometryLayout:** When a bus has an active `GeometryLayout`, seat components (`type == "seat"`) are sorted front-to-back (y) then left-to-right (x), grouped into rows by vertical proximity, and assigned stable IDs: row number + column letter (`1A`, `1B`, `2A`, …). These IDs are used by `valid_seats()`, `SeatHold`, `BookedSeat`, and the passenger seat map.

2. **Legacy fallback:** Buses without an active GeometryLayout continue to use `Bus.seat_layout` (`2+2` → A-D columns, `2+1` → A-C columns) and `Bus.seats` count, exactly as before. No existing booking is affected.

3. **Immutable snapshot per trip:** A `SeatMap` row is created lazily (first hold or booking for a trip). It snapshots the valid seat IDs at that moment. Subsequent layout edits do not alter existing trips' snapshots.

4. **Existing reservations merged into snapshot:** When `ensure_seat_map()` creates a snapshot for a trip that already has `BookedSeat` or active `SeatHold` records, those seat IDs are merged into the snapshot data (flagged with `reserved_before_snapshot: true`). This ensures a legacy-to-geometry transition never drops a seat that already has a reservation, even if the seat is not in the new geometry layout.

5. **Layout edit safety:** When an operator saves a new GeometryLayout, the server checks that no seat referenced by an active (future, scheduled) trip's SeatMap would be removed. For trips without a SeatMap yet, the server also inspects `BookedSeat` and active `SeatHold` records directly. If seats would be invalidated, the save is rejected with a clear 400 error.

6. **Passenger display uses authoritative snapshot:** The passenger GET `/passenger/book/<trip_id>` page uses `trip_valid_seats(trip)`, which returns the SeatMap snapshot once one exists. This means displayed seats always match booking validation seats, even after layout changes. Return trips follow the same rule.

7. **Concurrency safety:** `ensure_seat_map()` row-locks the trip (`SELECT ... FOR UPDATE`) and uses a savepoint (`begin_nested()`) before inserting, with `IntegrityError` handling to deduplicate concurrent creators. `seat_layout_designer` POST row-locks the bus (`SELECT ... FOR UPDATE`) to serialize concurrent layout saves.

## Model (app/models.py)

```python
class SeatMap(db.Model):
    """Immutable snapshot of valid seat IDs for a trip, derived from the bus layout."""
    __tablename__ = 'seat_map'
    id = db.Column(db.Integer, primary_key=True)
    trip_id = db.Column(db.Integer, db.ForeignKey('trip.id'), nullable=False,
                        index=True, unique=True)
    source = db.Column(db.String(20), nullable=False, default='legacy')  # 'legacy' or 'geometry'
    version = db.Column(db.String(32), nullable=False, default='2+2')    # seat_layout or geometry version
    # JSON: {seat_id: {row, col, component_id, type, x, y, width, height, reserved_before_snapshot?}}
    data = db.Column(db.Text, nullable=False, default='{}')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    trip = db.relationship('Trip', backref=db.backref('seat_map', uselist=False))
```

## Apply

Fresh installs: `flask --app run.py init-db` runs `db.create_all()`, which creates `seat_map` automatically.

Existing databases: `flask --app run.py upgrade-schema` runs `db.create_all()` (creates missing tables) followed by `upgrade_schema()`, which includes a `CREATE TABLE IF NOT EXISTS seat_map` guard plus the unique index.

**Backup before upgrading any database with data:**
```bash
cp instance/busventure.db instance/busventure.db.bak   # SQLite example
pg_dump ... > busventure_pre_b2.sql                    # PostgreSQL example
```

## Rollback

The `seat_map` table is additive and referenced by no foreign keys from other tables (only `seat_map.trip_id → trip.id`).

Options:
1. **Leave the table unused** (recommended — zero risk, no data impact).
2. `DROP TABLE seat_map;` — removes only the snapshot data. Existing holds and bookings remain valid because `BookedSeat.seat_no` and `SeatHold.seat_no` store seat IDs as plain strings; the seat map is a lookup cache, not the source of truth for already-booked seats. New trips without a snapshot fall back to legacy `Bus.seat_layout` seat generation.
3. Code-only revert: remove the `SeatMap` model, the `seat_ids_from_components`/`ensure_seat_map`/`trip_valid_seats` helpers, and the template changes. The `seat_map` table remains harmless if left in place.

No `down` migration is required (additive new table). Not run against production.

## B2 acceptance criteria — implementation status

| Criterion | Status |
|-----------|--------|
| C1: Canvas + palette + properties editing | Implemented (PR #45 earlier) |
| C2: Draggable + keyboard-operable placement | Implemented (PR #45 earlier) |
| C3: Server auth, ownership, CSRF, validation | Implemented (PR #45 earlier) |
| C4: Versioned, persisted layout; server validates | Implemented (PR #45 earlier) |
| C5: Undo/redo | Implemented (PR #45 earlier) |
| C6: Passenger seat map uses geometry seat IDs | **Implemented** (SeatMap + `valid_seats` integration) |
| C7: Preserve legacy layouts/bookings; lock after trips exist | **Implemented** (immutable SeatMap snapshot + reservation merge + layout safety gate) |

## Known limitations

- Browser-level (end-to-end) tests are not run: no browser testing packages (selenium/playwright/pytest-playwright) are installed in the sandbox. See `tests/BROWSER_TEST_LIMITATION.md`.
- Concurrency tests use file-based SQLite shared across threads; true PostgreSQL concurrency testing requires a PostgreSQL instance.
- Migration is not executed against production; production migration remains an owner-only decision.