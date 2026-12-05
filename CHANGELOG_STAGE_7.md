# Changelog — Stage 7

## Advanced booking update
- Added operator-managed per-trip boarding and dropping points.
- Added stop landmarks, stop order, stop type, and configurable extra charges.
- Added passenger stop selection for outbound and return trips.
- Added server-side stop validation and per-passenger fare calculation.
- Added immutable stop/charge snapshots on bookings.
- Added stop and fare details to the booking detail page.
- Added regression tests for stop configuration, stop ordering, fare calculation, and snapshot preservation.
- Kept the original application, UI, roles, and existing database records intact.
- Sleeper berth layouts remain a documented follow-up; this release does not claim them as implemented.
