# BusVenture Stage 5 — GPS-ready tracking

Stage 5 introduced a tracking data model and tracking views.

## Included

- A passenger can view trip tracking only when they own a confirmed, paid booking.
- The Salem–Chennai demo corridor displays a deterministic simulated position based on scheduled journey progress.
- An approved operator can post latitude, longitude, speed and status for trips owned by that operator.
- Tracking responses identify the location source as `simulated` or `operator`.

## Limitations

- No GPS device, SIM, mobile app, driver app, device authentication, webhook or background location service is connected.
- The simulated position is a straight-line interpolation between demo city coordinates, not a road-matched location.
- No traffic-aware ETA is calculated.

## Verification

The project includes pytest coverage for tracking access and simulated coordinates. Runtime pytest was not executable in the packaging environment because Flask dependencies were unavailable. See `TEST_REPORT.md` for the exact status.
