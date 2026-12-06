# BusVenture product benchmark guide

## Purpose
This guide directs autonomous research and implementation toward a polished, trustworthy bus-booking product. redBus, AbhiBus and MakeMyTrip are reference points for broad product patterns, not templates to copy. Verify current competitor capabilities with dated, cited public sources in research reports before making factual comparisons.

## Passenger experience opportunities
1. **Discovery and search** — clear origin/destination/date selection, return-trip support, useful filters, sorting, route duration, boarding/drop-off selection and empty-state guidance.
2. **Fare transparency** — show base fare, stop charges, discounts, taxes/fees if applicable, coupon impact and final payable total before confirmation. Never invent taxes or charges.
3. **Seat selection** — responsive, accessible seat map with a persistent legend, clear availability, selected-seat summary, hold expiry countdown and safe handling of concurrent selections.
4. **Booking confidence** — clear trip/operator details, cancellation terms where actually configured, support/contact path, booking status and payment status. Label demo payment honestly; do not imply real payment processing.
5. **Ticket and trip management** — easy ticket access, booking history, passenger/traveller details, boarding information, cancellation request status and share/print-friendly ticket.
6. **Trust and accessibility** — mobile-first layouts, keyboard navigation, readable contrast, validation near fields, clear error messages, privacy-aware handling of traveller details and no fake ratings/reviews.
7. **Retention** — saved travellers, recent searches, loyalty/coupons and notifications only where existing backend rules support them. Avoid spam or unconfigured external messaging.

## Operator experience opportunities
1. Fleet and vehicle records with clear document/maintenance status.
2. Trip creation/editing with route stops, pickup/drop points, driver assignment and capacity validation.
3. Passenger manifest and boarding workflow with minimal exposure of personal data.
4. Occupancy and booking summaries with CSV exports and useful empty/error states.
5. Clear revenue/commission reports, explicitly labelled demo/simulated wherever money is not real.
6. Driver workflow only when authentication, privacy, offline behavior and safety implications are designed and tested.

## Admin and service quality
- Actionable dashboards with meaningful counts and links to filtered records.
- Auditable account/operator/trip actions, clear status labels and safe confirmation for destructive operations.
- Support/complaint triage and visible resolution status.
- Abuse/fraud indicators should be explainable and advisory; never automatically penalize a person based only on a heuristic.

## Engineering acceptance standards
- Build one end-to-end slice at a time.
- Read current code and tests before changing behavior.
- Add regression tests for normal, boundary, unauthorized and concurrent cases where relevant.
- Preserve server-side ownership and role checks; never rely on front-end hiding.
- Preserve seat/booking/fare invariants and existing data.
- Do not add dependencies, paid APIs or integrations without owner review.
- Never copy competitor source, brand assets, exact layout, text or proprietary content.
- Report incomplete work and known limitations honestly.
