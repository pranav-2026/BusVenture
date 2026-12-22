# BusVenture — Wireframes and UI Blueprints

**Status:** Low-fidelity blueprints, not screenshots or implemented UI.  
**Principles:** mobile-first, accessible, low-bandwidth friendly, clear about availability and payment state.

## 1. Passenger discovery

~~~text
┌──────────────────────────────────────┐
│ BUSVENTURE                    [Menu] │
├──────────────────────────────────────┤
│ Where would you like to go?          │
│ FROM  [ Salem                 v ]    │
│  ⇅                                   │
│ TO    [ Chennai               v ]    │
│ DATE  [ Choose journey date   ▣ ]    │
│ PAX   [ 1 passenger           v ]    │
│          [ SEARCH BUSES ]            │
├──────────────────────────────────────┤
│ Popular routes                       │
│ [Salem → Chennai] [Salem → Bengaluru]│
└──────────────────────────────────────┘
~~~

States: empty, validation error, loading, no results, results, network failure. Never fabricate availability.

## 2. Search results

~~~text
┌──────────────────────────────────────┐
│ [←] Salem → Chennai   [Date] [Edit]  │
├──────────────────────────────────────┤
│ [Departure] [Price] [Bus type]       │
│ ┌──────────────────────────────────┐ │
│ │ Operator / bus name              │ │
│ │ 22:30 Salem ─────── 05:30 Chennai│ │
│ │ Duration • boarding/drop details │ │
│ │ Fare from ₹…   Live seat status  │ │
│ │                    [VIEW SEATS]  │ │
│ └──────────────────────────────────┘ │
└──────────────────────────────────────┘
~~~

Use actual server-returned operator, time, fare and availability. Clearly distinguish scheduled and estimated times.

## 3. Bus details and seat selection

~~~text
┌──────────────────────────────────────┐
│ [←] Bus details                      │
├──────────────────────────────────────┤
│ Operator • bus type • amenities      │
│ Salem → Chennai • boarding / drop   │
│ Select your seats                    │
│ ┌──────────────────────────────────┐ │
│ │ FRONT / DRIVER                   │ │
│ │ [D] [01] [02]   AISLE [03] [04] │ │
│ │     [05] [06]   AISLE [07] [08] │ │
│ │     [09] [10]   AISLE [11] [12] │ │
│ │ REAR                             │ │
│ └──────────────────────────────────┘ │
│ [Available] [Selected] [Unavailable] │
│ Selected: 0        Total: ₹—         │
│             [CONTINUE]               │
└──────────────────────────────────────┘
~~~

Seat labels and geometry come from the published layout version. The server revalidates seats when creating a hold; conflicts refresh the map.

## 4. Checkout and confirmation

~~~text
┌──────────────────────────────────────┐
│ Review your booking                  │
├──────────────────────────────────────┤
│ Route / service / date               │
│ Passenger details                    │
│ Seats and fare breakdown             │
│ Hold expiry countdown                │
│ Payment method / test-mode notice    │
│ [ ] Accept cancellation terms        │
│            [CONFIRM]                 │
├──────────────────────────────────────┤
│ Confirmation only after server      │
│ confirmation: reference, seats, state│
└──────────────────────────────────────┘
~~~

A payment redirect or client message is not proof of payment. Show pending, failed, expired and confirmed states accurately.

## 5. Operator dashboard and layout editor

~~~text
┌────────────────────────────────────────────────┐
│ BUSVENTURE OPERATOR                    [Profile]│
├───────────────┬────────────────────────────────┤
│ Dashboard     │ Fleet overview                 │
│ Buses         │ [Buses] [Trips] [Bookings]      │
│ Routes        │                                │
│ Schedules     │ Seat layout editor             │
│ Bookings      │ ┌────────────────────┬───────┐ │
│ Analytics     │ │    BUS CANVAS      │ Tools │ │
│               │ │ drag / align       │ Seat  │ │
│               │ │ aisle / preview    │ Driver│ │
│               │ │                    │ Aisle │ │
│               │ └────────────────────┴───────┘ │
│               │ [Undo] [Preview] [Save draft]  │
│               │ [Validate] [Publish version]   │
└───────────────┴────────────────────────────────┘
~~~

Editor requirements: snap-to-grid, collision/duplicate detection, seat labels/types, driver/door zones, accessible non-drag alternatives, undo/redo, draft preview and explicit publish. Publishing creates an immutable version and checks booking impact.

## 6. Administrator workspace

~~~text
┌────────────────────────────────────────────────┐
│ ADMIN • audited workspace                       │
├───────────────┬────────────────────────────────┤
│ Overview      │ Pending operator approvals     │
│ Operators     │ Users / reports / disputes     │
│ Listings      │ Audit events                   │
│ Reports       │ [Review] [Approve] [Reject]    │
│ Settings      │ Reason required for decisions  │
└───────────────┴────────────────────────────────┘
~~~

Admin actions require server-side authorization, confirmation for destructive actions and audit records.

## 7. Shared design-system requirements
- Consistent spacing, typography, color tokens, controls, cards and status indicators.
- Communicate status with text and icons, not color alone.
- Touch targets are comfortably sized; all actions work with keyboard and assistive technology.
- Forms show labels, inline validation and recoverable errors.
- Loading and empty states explain what is happening and what the user can do next.
- Respect reduced-motion preferences and avoid unnecessary animation.

## 8. Implementation sequence
Follow [ROADMAP.md](../ROADMAP.md). Build shared shell and design tokens before feature screens. Validate each screen against real API states and role permissions before marking it complete.
