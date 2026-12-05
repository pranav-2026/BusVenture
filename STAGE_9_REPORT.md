# BusVenture Stage 9 — Admin Pro implementation report

## Starting point and preservation
- Built directly on the supplied BusVenture Stage 8 ZIP; this is not a replacement application.
- Retained the Flask/SQLite architecture, existing app factory, route blueprints, Stage 1–8 templates, booking/seat-hold logic, passenger and operator dashboards, simulated payments, and Stage 8 Operator Pro routes.
- Changes to existing tables are additive. No existing table or record is intentionally dropped.

## Stage 9 features implemented in this increment

### Admin Pro workspace
- Redesigned `/admin/dashboard` as a professional admin overview with an administrator identity panel and persistent navigation sidebar.
- Sidebar links to operator management, passengers, security logs, booking logs, operator logs, fraud alerts, theme/website settings, commission rules, refund management, separately accessible analytics branches, and CSV exports.
- Dashboard KPI cards show total passengers, total operators, approved operators, buses, trips, bookings, and commission recorded in the current month.
- Pending operator applications, open fraud alerts, and recent audit activity are shown below the KPI area.

### Analytics / business intelligence
- Separate routes for overview, revenue, bookings, operators, routes, fleet, expenses, commissions, refunds and reviews.
- Daily, weekly, current-month and year-to-date successful demo-payment revenue; daily/weekly/monthly/yearly commission figures; and a six-calendar-month trend table.
- Booking totals and confirmed/cancelled counts.
- Operator counts and approved operator counts.
- Route and fleet booking leaders.
- Expense totals by category, refund status counts, pending payout count, review count and average rating.
- Revenue breakdown by route, vehicle and operator; operator detail page includes their buses, drivers, trips, bookings, commission snapshots, payouts and expenses.

### Commission and financial controls
- Global, operator-specific, route-specific, and operator+route commission scopes.
- Specific rules take precedence over operator-only, route-only, and global rules.
- Each successful simulated payment snapshots the chosen rate, rule name, gross, commission and operator amount; changing rules does not rewrite old booking commission records.
- Commission analytics include payout history and admin status controls. Payout status is administrative only; no funds are transferred.

### Fraud monitoring
- Rule-based alerts for unusually frequent booking creation, repeated cancellations, frequent coupon-bearing bookings, possible duplicate simulated payment records, repeated failed login attempts by IP, high operator/admin activity, and frequent commission-rule changes.
- Severity labels and an admin review/resolution workflow.
- Alerts are signals for investigation, not findings of guilt; no machine-learning or external fraud provider is claimed.

### Audit logs
- Audit model extended with category, IP address, target type/ID, before/after fields and created timestamp index.
- Detailed logs for login failures/successful mutation paths, account registration/logout, booking creation/payment, operator account changes, driver changes, trip assignment/verification, expense creation, vehicle-photo upload/deletion, commission changes, payout/refund changes, and report/log exports.
- Generic successful POST event capture complements detailed event records and deliberately does not store submitted form values or passwords.
- Separate security, booking, operator and general log views, showing timestamps, actors, targets, IPs, details and available before/after values, with CSV export for each and all logs.

### Platform settings
- Store website display name and accent colour (red, blue, violet, green).
- Operator registration and passenger booking feature flags are enforced in the registration and booking flows.
- Maintenance-mode flag is stored and audited, but is not yet an access-blocking maintenance gate.

### Operator dashboard and vehicle photos
- Added a visible Manage Drivers button to the operator dashboard, linking to `/operator/drivers`.
- Added a Manage Expenses action linking to `/operator/expenses`.
- Added current-trip callout, trip selector, selected-trip booking-count summary, individual trip booking counts and status labels. Counts include bookings where the trip is either outbound or return trip.
- Added secure operator-owned bus photo deletion alongside existing upload and display. File deletion is limited to the selected bus/photo belonging to the signed-in operator. Passenger trip search results now display the first uploaded bus photo when available.

### Exports
- CSV export for all/security/booking/operator/general audit logs.
- CSV export for passengers, operators, buses, trips, bookings, commissions, expenses, payouts, refunds and fraud alerts.
- Export rows are guarded against spreadsheet formula injection.

## Database changes
- New tables: `fraud_alert`, `platform_setting`.
- Additive columns on `audit_log`: `category`, `ip_address`, `target_type`, `target_id`, `before_value`, `after_value`.
- Additive columns on `commission_rule`: `operator_id`, `route_id`.
- `flask --app run.py upgrade-schema` calls `db.create_all()` and adds missing columns/indexes without dropping existing records.

## Verification performed
- Python source compilation: PASS (`python -m compileall -q app tests run.py`).
- Jinja syntax parsing: PASS (44 HTML templates parsed).
- ZIP integrity: checked after packaging.
- Runtime Flask/pytest tests: NOT RUN. Flask and its extensions are not installed in this build environment, and pip installation could not reach the package index because network/DNS was unavailable. New Stage 9 route tests were added to `tests/test_stage9_admin_pro.py` but are unexecuted here.

## Known limitations / not claimed as production-ready
- Fraud monitoring is deterministic rule-based screening. It can produce false positives and requires an administrator to investigate; it is not AI fraud detection.
- The current application still uses simulated payment records. Duplicate-payment alerts only flag patterns in those local records; there is no payment gateway reconciliation.
- Maintenance mode is a saved setting only and does not currently block site access.
- Accent colour and website name are applied to the shared layout; a complete theme-management system with uploaded logos, custom domains, SEO controls and email templates is not included.
- Analytics are based on the local database and available Stage 1–8 fields. They are not a certified accounting ledger; platform operating costs, tax, GST and real settlement are not implemented.
- Audit logs cover detailed sensitive actions and successful POST endpoints, but not every field-level change in every historic route. Historical actions cannot be reconstructed retroactively.
- Payout updates only change local status; no bank transfer occurs. Refund statuses remain simulated.
- No real GPS, AIS-140/VLTD, VAHAN, SMS, WhatsApp, email or live payment integration is enabled.
- Full runtime, concurrency, migration-on-copy, penetration and production deployment tests remain to be run on the user's Linux Mint environment.
