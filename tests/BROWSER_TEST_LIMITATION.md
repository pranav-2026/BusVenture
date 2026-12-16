# Browser-Level Test Limitation — B2 Seat-Layout Integration

## Status

Browser-level (end-to-end) tests are **not run** in this PR. No browser testing
packages are installed in the sandbox (selenium, playwright, pytest-playwright
are all absent). Installing them would require network access and package
installs, which are outside the scope of this code-only change.

## What is covered instead

All browser-facing behavior is covered by backend tests in
`tests/test_seat_layout.py`:

| Behavior | Backend test |
|---|---|
| Stable seat ID generation from geometry | `test_seat_ids_from_components_basic` |
| Seat row grouping for templates | `test_build_seat_rows` |
| Geometry-aware valid seats | `test_compute_valid_seats_uses_geometry` |
| Legacy fallback (2+1 / 2+2) | `test_compute_valid_seats_legacy_fallback` |
| SeatMap snapshot immutability | `test_ensure_seat_map_is_immutable` |
| unique constraint on SeatMap.trip_id | `test_ensure_seat_map_unique_constraint` |
| valid_seats accepts layout seats | `test_valid_seats_geometry_accepts_layout_seats` |
| valid_seats rejects too many seats | `test_valid_seats_geometry_rejects_too_many` |
| Hold rejects invalid geometry seat | `test_hold_seats_rejects_invalid_geometry_seat` |
| Booking with geometry layout | `test_book_with_geometry_layout` |
| BookedSeat unique constraint prevents double booking | `test_booked_seat_unique_constraint_prevents_double_booking` |
| Layout edit rejects removing held seat | `test_layout_save_rejects_removing_held_seat` |
| Layout edit allowed when no active trips | `test_layout_save_allowed_when_no_active_trips` |
| Existing booking seat labels preserved | `test_existing_booking_seat_labels_preserved` |
| upgrade_schema creates seat_map table | `test_upgrade_schema_creates_seat_map_table` |

## Browser test scaffolding (for future use)

When browser dependencies are installed, add a file such as
`tests/test_seat_layout_browser.py` using pytest-playwright or selenium. Key
scenarios to cover:

1. Passenger opens `/passenger/book/<trip_id>` and sees seat map rendered from
   `seat_rows` (not `bus.seat_layout`/`bus.seats`).
2. Selecting seats and submitting holds them for 8 minutes.
3. Second passenger attempting to book an already-held seat is rejected.
4. Operator editing a layout to remove a held seat is blocked with a 400 error.
5. Seat IDs are stable (1A, 1B, ...) across page reloads.

Install browser deps before running:

```bash
pip install pytest-playwright
playwright install chromium
```

Then run: `python -m pytest tests/test_seat_layout_browser.py`
