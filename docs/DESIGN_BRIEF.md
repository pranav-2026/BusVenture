# BusVenture — Design Brief

**Status:** Product-wide principles plus focused B2 seat-editor brief.  
**Scope note:** General page redesign is handled separately; this brief does not authorize unrelated UI changes in Segment B.

## 1. Product experience

BusVenture should feel clear, trustworthy and operationally understandable. Passenger booking should prioritize confidence and clarity; operator tools should prioritize precision and efficiency; admin tools should prioritize oversight and traceability.

## 2. Shared design principles

- Use consistent typography, spacing, component states and design tokens.
- Maintain readable contrast in light and dark themes.
- Never communicate seat status by color alone; pair color with labels, icons, patterns or accessible text.
- Provide clear focus indicators, keyboard-operable controls and semantic labels.
- Make forms explain required input and validation errors near the relevant field.
- Confirm destructive or consequential actions and provide safe cancellation.
- Design responsive layouts for narrow and wide screens.
- Avoid decorative complexity that hides booking status or operational risk.

## 3. Seat-layout editor — B2 design brief

### Primary user

Bus operator configuring the physical seat arrangement of a bus.

### Core workspace

- Main canvas: clear top-down bus outline with front/rear orientation, driver area and central aisle where relevant.
- Right-side component panel: supported elements (for example seat types and driver/utility elements) with clear drag affordances.
- Properties area: selected element's supported properties, stable seat label/identifier and position.
- Toolbar: save, undo/redo if supported, zoom/fit and preview; do not display controls that are not implemented.
- Validation summary: actionable messages for overlap, out-of-bounds placement, duplicate seat labels/IDs and unsupported layouts.

### Interaction requirements

- Dragging should show a placement preview and snap to a consistent geometry grid.
- Elements should align predictably; aisle and row spacing should remain visually legible.
- Selected elements need visible focus/selection affordances and accessible non-drag alternatives where feasible.
- Deleting or changing a seat must explain consequences when trips, bookings or holds reference it.
- Saving must show pending, success, validation failure and stale-version/conflict states.
- The operator should be able to preview how the passenger-facing map will appear.

### Passenger seat map

- Show bus orientation and rows clearly.
- Distinguish available, selected, held and booked seats with text/accessible state, not color alone.
- Make selection, hold expiry and conflict feedback understandable.
- Preserve stable seat labels across operator layout revisions and existing bookings.

### Visual constraints

Follow the repository's current design tokens and established visual system unless a separate approved design task changes them. Avoid broad CSS rewrites, new paid design libraries or unrelated page restyling in B2.

## 4. Responsive and accessibility baseline

On smaller screens, the editor may adapt the component panel into a collapsible/drawer layout, but must not make seat selection unusable. Support keyboard navigation and non-drag placement/editing for core operations where feasible. Test with zoom and high-contrast settings.

## 5. Design acceptance

The editor is accepted when an operator can understand bus orientation, place and align supported elements, identify validation problems, save safely, and preview the same stable seat map passengers will use—without breaking existing bookings or holds.
