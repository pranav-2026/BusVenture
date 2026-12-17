# BusVenture — Application Flow Document

**Status:** Baseline journey map; verify routes and screen details against current implementation.

## 1. Roles and global entry

`Visitor → Register / Sign in → Authenticated application`

After authentication, server-side role and account status determine permitted destinations:

- Passenger → search, trip details, seat selection, booking and account area.
- Operator → operator dashboard, owned fleet/routes/trips and operational tools; approval/status restrictions apply.
- Administrator → admin dashboard and platform-wide controls.

Unauthenticated, suspended, unapproved or unauthorized requests must receive safe redirects/errors according to the existing auth policy. Hiding a button is not authorization.

## 2. Passenger discovery and booking

1. Open search.
2. Enter origin, destination and travel date (plus supported filters/return date).
3. Review matching trips and trip details.
4. Load the selected trip's seat map and availability.
5. Select seats and traveller information.
6. Request a temporary seat hold.
7. Server validates seat identifiers and availability and creates/refreshes the hold atomically.
8. Review fare, coupon/loyalty and boarding/drop selections where available.
9. Confirm booking/payment flow.
10. Demo payment is simulated; server records the resulting booking state.
11. View booking, PNR/ticket and verification details.

**Failure branches:** no trips; invalid seat; seat already booked; active hold conflict; expired hold; fare/stop validation failure; booking/payment failure; session expiry. Always preserve the server as authority and show the current state after a conflict.

## 3. Passenger account and post-booking

Passenger can access owned bookings, traveller profiles, notifications, favourites, loyalty information, complaints and supported review flows. Every resource lookup must enforce ownership on the server. Ticket verification uses its verification token and must not reveal unrelated passenger data.

## 4. Operator workflows

1. Register/sign in as operator.
2. Wait for administrator approval/activation where required.
3. Open operator dashboard.
4. Manage owned buses and bus photos/vehicle records.
5. Manage owned routes and ordered stops.
6. Create/manage trips and configure trip stops, driver assignments and status.
7. Review passengers/bookings and supported reports.
8. Manage drivers, expenses, maintenance and other enabled operator tools.

All object IDs received from the browser must be checked against the authenticated operator's ownership. Operators must not access or mutate another operator's records.

## 5. Administrator workflows

1. Sign in with administrator identity.
2. Review platform dashboard and analytics.
3. Manage operator/passenger status and approvals.
4. Review bookings, complaints, refunds, commissions, payouts, fraud alerts and audit logs where implemented.
5. Manage platform settings and exports.
6. Record administrative actions in audit logs where required.

Privileged operations require server-side admin authorization and safe audit records. Fraud alerts are signals, not proof.

## 6. Segment B2 — seat layout designer flow

1. Operator opens an owned bus in the seat-layout editor.
2. System loads the current saved layout and its version, not a browser-only guess.
3. Right-side component panel exposes only supported layout elements.
4. Operator drags an element onto the bus canvas; geometry snaps to the documented grid/alignment rules.
5. Operator edits permitted properties and receives immediate validation feedback.
6. Save submits the proposed layout and expected current version.
7. Server validates component types, bounds, overlap, unique stable seat IDs/labels and compatibility.
8. If the layout is stale, invalid or conflicts with protected trips/bookings/holds, save is rejected with a clear explanation.
9. On success, the new version is persisted and operator preview is refreshed.
10. Passenger trip seat map consumes the appropriate layout snapshot and overlays trip-specific availability from bookings/holds.
11. Booking and hold requests use stable seat identifiers and existing server-side conflict protections.

**Required safety branch:** if the bus/trip has existing bookings or active holds, the system must preserve seat identity and historical mapping. It must not silently renumber, delete, reassign or release seats. The approved migration and compatibility policy must be applied before editing such a layout.

## 7. Cross-cutting states

- Loading, empty, success, validation error, permission denied, not found, conflict, expired session and server error.
- Every irreversible or financially meaningful action requires clear confirmation and server confirmation.
- No UI state may imply real payment, live GPS or external notification delivery when the integration is simulated/unavailable.
