# BusVenture — Stage 9 Admin Pro

BusVenture is a lightweight Flask + SQLite bus-booking learning application. It has original red/white branding, passenger/operator/admin roles, database-backed trips, demo payments and downloadable tickets. This is a local demonstration project, **not a production-ready commercial ticketing system**. Do not collect real payment credentials or rely on it for real passenger operations.

## Existing Phase 3 features and Stage 5 additions

- **Stage 5 bus tracking:** paid passengers can view a clearly labelled simulated location for the Salem–Chennai demo corridor. Operators can post validated location updates for their own trips. This prepares the data flow but does not connect GPS hardware.
- **Timed seat holds:** passengers hold selected seats for 8 minutes; active holds are checked before expired-hold cleanup, and a competing passenger is rejected. A booking created for demo payment reserves its seats for up to 10 minutes, after which unpaid bookings expire and release seats.
- **Bus top-view seat map:** front/driver area, visible central aisle, row numbers, available/selected/booked/held states and male/female markers when a booking preference was recorded. Operators can choose 2+2 or 2+1 seat layouts when creating a bus. Layout changes are locked after trips are created so existing seat labels do not shift.
- **Return trips:** search supports a return date and shows reverse-route trips. A round trip can be booked together with separate outbound and return seat selections.
- **Operator management:** create and edit owned buses, routes and trips; delete buses/routes only when they have no trip records; cancel trips; see passenger bookings; export operator CSV reports. Ownership checks are enforced server-side.
- **Administrator tools:** approve/reject/suspend/reactivate operators; suspend/reactivate passenger accounts; activate/deactivate buses; cancel trips/bookings; manage coupons and complaints; export all bookings as CSV.
- **Loyalty redemption:** earn points on successful demo payment; redeem at checkout at 100 points = ₹10; points are restored/reversed on cancellation.
- **Notification centre:** passengers can mark one notification or all their notifications as read.
- **Route map:** Leaflet + OpenStreetMap map with city lookup and a suggested road route from the public OSRM demo service. It needs internet access and is an indicative road route, not a guaranteed bus route or live vehicle tracker.
- **Reports:** CSV exports for operator and admin booking records.
- **Black-and-white PDF ticket:** monochrome layout with booking information and a QR code containing a verification URL/token. The verification page checks the booking against the database.
- **Automated tests:** pytest tests cover basic startup, registration, search, duplicate-seat database constraints, timed holds, return booking, operator ownership and protected report routes. Runtime test status is described below.

## Requirements

- Linux Mint MATE 21.3 or another Python 3.10+ system
- Python 3, `python3-venv`, `python3-pip`
- Internet access for first-time dependency installation and for external map tiles/geocoding/routing
- VS Code recommended

## Install in VS Code on Linux Mint

1. Extract the ZIP.
2. Open the extracted `BusVenture Stage 9` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Run each command:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` and set a private, random `SECRET_KEY`. Do not share the `.env` file.

## Database setup and upgrade

For a new database:

```bash
flask --app run.py init-db
```

For an existing BusVenture database, **make a backup first**, then run:

```bash
flask --app run.py upgrade-schema
```

The upgrade command adds the new columns required by this package and does not drop existing tables or records. It is an additive compatibility helper, not a substitute for a reviewed Alembic migration in production. For future versioned migrations, use Flask-Migrate and review every generated migration before applying it.

## Create administrator and demo data

```bash
flask --app run.py create-admin
flask --app run.py seed-demo
```

The admin command asks for the email, display name and password in the terminal. Admin registration is not public. Demo data creates an approved demo operator, a Salem → Chennai trip and a `WELCOME10` coupon. When a new demo operator is created, the CLI generates a random password and displays it once. Save it securely; the password is not stored in the source code. If the demo operator already exists, its password is not changed or displayed.

## Start the application

```bash
python run.py
```

Open <http://127.0.0.1:5000>.

## Suggested first test flow

1. Register a passenger account.
2. Search the demo Salem → Chennai trip.
3. Select seats in the bus top-view map.
4. Press **Hold seats & continue**. The seat hold lasts 8 minutes.
5. Optionally enter `WELCOME10` or redeem loyalty points if available.
6. Complete a simulated payment. No real money is transferred.
7. Open the booking and download the black-and-white PDF ticket.
8. Register an operator account. An administrator must approve it before operator tools are available.
9. Use the admin dashboard to manage accounts, fleet, trips, coupons, complaints and CSV exports.

## Automated tests and verification

Install test dependencies and run:

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

Static checks performed while preparing this package:

- Python source compilation: passed.
- Jinja template syntax scan: passed; 26 templates parsed with zero syntax errors.
- ZIP integrity: checked after packaging.

**Runtime tests were not executed in the build environment.** Flask and its extensions were not installed there, and package installation failed because network/DNS access was unavailable. The prior Stage 5 run supplied by the project owner showed 13 passing tests and one failing competing-seat-hold test. This package changes the hold-check ordering and adds regression coverage, but the fix must be confirmed by running the full pytest suite on the owner's Linux Mint machine. Application startup, database migrations, concurrent booking behaviour and PDF generation are not claimed as passed. Run the commands above on your Linux Mint laptop to verify the complete application.

## Important limitations

- All payments and refunds are simulations. No gateway, UPI or banking integration exists.
- The map is a suggested city-to-city road route from public services. It does not track a bus live and may differ from the operator's actual route.
- The seat map supports 2+2 and 2+1 seated layouts. Sleeper upper/lower berth mapping is not implemented.
- Gender preference is a simple booking-level marker, not a verified passenger identity or a full per-passenger seat assignment workflow.
- Email and SMS delivery are not configured; notifications are in-app only.
- The application has not passed a production security audit or a full concurrency/load test. A random development secret is generated if SECRET_KEY is absent; production startup explicitly requires SECRET_KEY. SQLite is suitable for local development; use PostgreSQL and reviewed migrations before any multi-user deployment.
- Protect the database and backups because they contain account and booking information.

## Folder map

- `app/__init__.py` — app factory, CLI commands and additive schema upgrade
- `app/extensions.py` — Flask extensions
- `app/models.py` — database models and constraints
- `app/routes.py` — passenger, operator, admin, booking, seat-hold, map and reporting routes
- `app/templates/` — Jinja pages
- `app/static/css/style.css` — responsive UI and seat-map design
- `app/static/js/app.js` — browser interactions
- `tests/` — pytest test suite
- `config.py`, `.env.example`, `requirements.txt`, `requirements-dev.txt`, `run.py`

## Stage 5.1 changes

- Hardened active seat-hold conflict checks and added regression tests for competing passengers.
- Added 2+1 seat layout support alongside 2+2, with server-side seat validation.
- Prevented seat-layout changes after trips exist.
- Added a mark-all-notifications-read action.
- Corrected duration sorting and return-trip date/time comparison.
- Release temporary holds when an operator cancels a trip.

See `CHANGELOG.md` and `TEST_REPORT.md` for details and verification limits.

## Stage 6 UI foundation

Stage 6 adds a responsive premium homepage, recent route shortcuts, light/dark theme switching, browser-local accent customisation, search sorting tabs, departure-time filters, bus-type filtering and a refreshed passenger profile page. See `STAGE_6_REPORT.md` for implemented features, external integration boundaries and verification limits.

To run locally, activate `.venv`, install `requirements.txt`, then use the existing setup commands in this README. Start the server with `python run.py` and open `http://127.0.0.1:5000`.


## Stage 7 — Advanced booking foundation

Stage 7 adds saved traveller profiles, optional saved-profile selection during booking, immutable traveller snapshots on bookings, and profile ownership checks. See `STAGE_7_REPORT.md` for exact scope and remaining work.


## Stage 7 — Advanced booking update

Operators can now add, edit, and disable boarding/drop points for each trip, including landmarks, order, and additional per-passenger charges. Passengers can choose separate stops for outbound and return journeys. The server validates the stop choices and calculates the additional fare. Booking stop details are stored as snapshots, so later stop edits do not rewrite existing tickets.

Upgrade an existing database after backing it up:

```bash
flask --app run.py upgrade-schema
```

See `STAGE_7_REPORT.md` for exact scope, test status, and limitations. Sleeper upper/lower berth maps are not yet implemented; the current seat map still supports the existing 2+1 and 2+2 seater layouts.


## Stage 8 — Operator Pro additions

This Stage 8 working increment builds on the supplied Stage 7 code and retains its existing booking, seat-hold, passenger, operator, admin, coupon, loyalty, map, PDF-ticket and notification foundations.

### Available Stage 8 screens

- Operator → **Drivers** (`/operator/drivers`): create driver records and activate/deactivate them.
- Operator → **Manage buses → Vehicle records**: upload JPG/PNG/WebP bus photos, record insurance/fitness/permit expiry details, and add maintenance history.
- Operator → **Manage trips**: assign an existing operator-owned active driver to a trip and record operator-confirmed trip start/completion.
- Operator → **Expenses**: record fuel, toll, wages, maintenance, repairs and other expenses.
- Operator → **Routes → Manage ordered stops**: create reusable, ordered route stops.
- Admin → **Commission settings**: configure commission percentage. Each successful demo payment snapshots the then-active rule and stores gross, commission and operator amount. Later rule changes do not rewrite historical commission records.
- Admin → **Refund requests**: review refund requests if/when created by a future passenger request workflow. Statuses are administrative/simulated only; no real refund is issued.

### Database upgrade

Back up your existing `instance/busventure.db` before running:

```bash
flask --app run.py upgrade-schema
```

The command uses `db.create_all()` for new Stage 8 tables and additive column upgrades for existing bus/trip/review tables. It does not intentionally drop existing tables or records. Keep the original Stage 7 ZIP and a separate database backup.

### Important Stage 8 limitations

This is an incremental development build, not a production-ready operator platform. The following requested work remains incomplete and must not be treated as operational:

- Sleeper berth layouts, recurring/seasonal trip schedules, dynamic occupancy pricing, cancellation/rescheduling policy configuration.
- Driver-specific login/dashboard, offline sync, shift/rest-hour enforcement, DVIR forms, and sensor-backed driver scoring.
- Automated scheduled SMS/WhatsApp/email reminders and boarding geofence alerts. Existing in-app notifications remain; external delivery is not configured.
- GPS hardware, AIS-140/VLTD and VAHAN integrations. Existing tracking remains simulated or operator-entered only.
- Full multi-category review workflow and rating averages. Existing Stage 7 review route remains.
- Passenger refund-request submission, payout initiation/settlement, complete commission/payout accounting and full finance reporting.
- Complete vehicle photo presentation in passenger search cards and image deletion controls.
- Fleet status controls and comprehensive vehicle/driver document upload vault.
- Full admin operator detail drill-down, reward-rule editing, and expanded coupon edit/delete workflow.

No real payment, refund, payout, GPS device, SMS, WhatsApp, email, AIS-140 or VAHAN integration is enabled. Driver records and operator-confirmed trip status changes are local application records only.

### Stage 8 verification performed for this package

- Python source compilation: PASS.
- Jinja template parsing: PASS (all templates parsed).
- ZIP integrity: checked after packaging.
- Runtime pytest: BLOCKED because Flask is not installed in the build environment (`ModuleNotFoundError: No module named 'flask'`). The runtime suite has not passed and must be run on Linux Mint after installing `requirements.txt` and `requirements-dev.txt`.


## Stage 9 — Admin Pro and Business Intelligence

Stage 9 adds the Admin Pro workspace on top of the Stage 8 application. It includes:

- A persistent admin sidebar showing the administrator identity, with direct navigation to operator management, passengers, security logs, booking logs, operator logs, fraud alerts, platform settings, commission rules, refunds, analytics branches and exports.
- Dashboard KPI cards for total passengers, total operators, approved operators, buses, trips, bookings and commission earned in the current month.
- Separate analytics pages for overview, revenue, bookings, operators, routes, fleet, expenses, commissions, refunds and reviews. These report database-backed figures and six-month revenue/commission history.
- Operator detail drill-down for fleet, drivers, trips, bookings, commissions, payouts and expenses.
- Global, operator-specific, route-specific and operator+route commission rules. The applicable rule is snapshotted on successful simulated payment; old commission records are not recalculated when rules change.
- Rule-based fraud alerts for unusual booking volume, repeated cancellations, coupon-heavy booking activity, possible duplicate simulated payments, repeated failed logins, high operator activity and frequent commission changes. Alerts are review signals, not proof of fraud.
- Categorised audit logs for security, booking and operator activity, plus CSV exports for all logs and individual categories.
- Platform settings for website display name, accent colour, operator registration and passenger booking flags. Operator registration and booking flags are enforced. Maintenance mode is saved but does not yet block access.
- CSV exports for passengers, operators, buses, trips, bookings, commissions, expenses, payouts, refunds and fraud alerts.
- Operator dashboard links for driver management and expenses, a current-trip selector, trip statuses and trip-specific booking counts. Counts include outbound and return-trip bookings.
- Bus photo deletion for photos owned by the signed-in operator.

### Stage 9 database upgrade

Back up `instance/busventure.db` before running the additive upgrade:

```bash
flask --app run.py upgrade-schema
```

New tables are created for fraud alerts and platform settings. Audit log and commission rule columns are added if missing. See `migrations/STAGE_9_SCHEMA.md` for notes.

### Stage 9 verification

Static Python compilation and Jinja parsing were completed. Runtime tests were not run in the build environment because Flask dependencies were unavailable and package-index access failed. Install requirements and run `python -m pytest -q` on Linux Mint. See `STAGE_9_REPORT.md` and `TEST_REPORT_STAGE_9.md`.

### Stage 9 limitations

- Fraud detection is rule-based and can create false positives; admins must investigate.
- Payments/refunds remain simulated; payout status changes do not transfer money.
- Maintenance mode is a saved flag only.
- Analytics reflect available local records and are not a certified accounting ledger. No GST, tax or real settlement is included.
- Audit events are not retroactive; older actions cannot be reconstructed. Field-level before/after values are only populated for selected detailed events.
- No real GPS, AIS-140/VLTD, VAHAN, SMS, WhatsApp, email or payment gateway integration is enabled.
- Full runtime, migration, concurrency, security and production deployment testing remains outstanding.
