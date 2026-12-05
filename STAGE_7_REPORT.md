# BusVenture — Stage 7 Advanced Booking

## Starting point and preservation
This package upgrades the supplied Flask application in place. It retains the existing authentication, operator/admin roles, trip search, passenger profiles, favourites, notifications, demo payments, PDF ticket generation, cancellation, reports, route map, theme/UI assets, and existing booking/seat-hold implementation.

## Implemented in this update
- Operator trip stop management: add, edit, and disable boarding/drop stops, with stop type, landmark, route order, and non-negative per-passenger extra charge.
- Passenger stop selection for outbound and return trips.
- Server-side stop ownership/trip validation and route-order validation.
- Server-side fare addition for each selected passenger and each direction. Existing coupon/loyalty discounts are applied after the configured stop charges are included in the subtotal.
- Immutable booking stop snapshots preserve names, landmarks, and charges when an operator later edits or disables a stop.
- Booking detail page displays the saved stops and a fare summary.
- Existing trip defaults remain available when a trip has no custom stops.
- Added regression tests for stop management, fare addition, snapshot preservation, and invalid stop order.
- All database additions are additive tables (`trip_stop`, `booking_stop_selection`). Existing tables and records are not dropped.

## Database upgrade
Back up the existing SQLite database first. From the project folder with the virtual environment activated:

```bash
flask --app run.py upgrade-schema
```

The existing command runs `db.create_all()` and the project's additive schema helper. It creates the new Stage 7 tables without deleting existing users, operators, buses, trips, bookings, or other records. Keep a separate backup before upgrading.

## Verification performed in this build environment
- Python compilation (`compileall`): passed.
- Jinja template syntax parsing: passed.
- ZIP integrity: passed after packaging.
- Runtime pytest suite: **not run**. Flask and Flask-SQLAlchemy were absent in the build environment. Installing them failed because package-index DNS/network access was unavailable. Do not treat runtime tests as passed. Run `python -m pytest -q` on Linux Mint after installing `requirements-dev.txt`.

## Remaining limitations (not represented as completed)
- Sleeper upper/lower berth layouts and true window/aisle berth metadata are not implemented in this package; current seat-map validation remains the existing 2+1 and 2+2 seater layouts.
- Seat allocation remains based on the existing bus seat map; saved seat preference is not a guaranteed allocation.
- Real payment gateway, actual refund processing, live GPS hardware, SMS/email delivery, and production security certification are not implemented. Demo payment/refund and tracking must remain labelled simulations.
- Tax and platform fees are not added because no configured policy exists.
- SQLite concurrency should be re-tested on the target machine. For production multi-operator traffic, use PostgreSQL and reviewed migrations.

## Suggested manual test
1. Log in as an approved operator and open a trip's **Stops** page.
2. Add a boarding stop at order 1 and a drop stop at order 2, with sample charges.
3. Log in as a passenger, hold a seat, select both stops, and confirm the displayed estimated total.
4. Submit the booking and inspect the booking details page.
5. Edit/disable the stop and confirm the saved booking still shows the original snapshot.
6. Run the full test suite.
