# BusVenture — API Documentation

**Status:** Proposed API contract. The current repository is an application foundation; these are design contracts, not verified deployed routes.  
**Style:** JSON over HTTPS, versioned under /api/v1.

## 1. Conventions
- Content type: application/json.
- Authentication uses the selected secure session or bearer integration; never put secrets in URLs.
- Authorization is enforced server-side.
- IDs are opaque UUIDs; timestamps are ISO 8601 UTC.
- Mutating booking/payment operations accept idempotency keys.
- Never trust client-supplied price, role, operator ownership, availability or payment state.

## 2. Common response shapes

Success:
~~~json
{
  "data": {},
  "meta": { "requestId": "req_example" }
}
~~~

Validation error:
~~~json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request contains invalid fields.",
    "fields": { "departureDate": "Must be a valid future date." }
  },
  "meta": { "requestId": "req_example" }
}
~~~

Common statuses: 200 read/update, 201 created, 202 pending, 204 no content, 400 malformed request, 401 unauthenticated, 403 unauthorized, 404 missing resource, 409 inventory/state conflict, 422 validation/business rule, 429 rate limited, 500 unexpected server error.

## 3. Identity and profile

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | /auth/session | Public/session | Read current session |
| POST | /auth/sign-up | Public, rate-limited | Create passenger account |
| POST | /auth/sign-in | Public, rate-limited | Authenticate |
| POST | /auth/sign-out | Authenticated | End session |
| GET | /me | Authenticated | Read own profile |
| PATCH | /me | Authenticated | Update permitted profile fields |
| POST | /me/phone/verification | Authenticated, rate-limited | Start phone verification |
| POST | /me/phone/verification/confirm | Authenticated, rate-limited | Confirm challenge |

Profile update example:
~~~json
{ "displayName": "Example Passenger" }
~~~

## 4. Discovery and trip details

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | /stops?query= | Public | Search known stops |
| GET | /routes | Public | Discover published routes |
| GET | /trips?from=&to=&date=&passengers= | Public | Search published trips |
| GET | /trips/{tripId} | Public | Read trip details |
| GET | /trips/{tripId}/seats | Public | Read seat map and availability |

Search parameters must be validated and bounded. Return only published services and server-calculated fares/availability.

## 5. Holds and bookings

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | /trips/{tripId}/holds | Passenger | Create expiring seat hold |
| GET | /holds/{holdId} | Hold owner | Read hold state/expiry |
| DELETE | /holds/{holdId} | Hold owner | Release hold |
| POST | /bookings | Passenger | Confirm booking from valid hold |
| GET | /bookings | Passenger | List own bookings |
| GET | /bookings/{bookingId} | Owner/authorized staff | Read booking |
| POST | /bookings/{bookingId}/cancel | Owner/authorized staff | Request cancellation |

Create hold:
~~~json
{
  "seatIds": ["seat_uuid_1", "seat_uuid_2"],
  "idempotencyKey": "client-generated-unique-key"
}
~~~

A conflict returns 409 SEAT_UNAVAILABLE. The server decides expiry and validates seats against the trip's published layout version.

Create booking:
~~~json
{
  "holdId": "hold_uuid",
  "passengerDetails": [{ "name": "Example Passenger" }],
  "idempotencyKey": "another-unique-key"
}
~~~

The server calculates amount from the authoritative trip fare. Client totals are never accepted.

## 6. Operator endpoints

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | /operator/applications | Authenticated user | Submit operator application |
| GET | /operator/me | Approved operator member | Read operator workspace |
| GET/POST | /operator/buses | Operator member | List/create buses |
| GET/PATCH | /operator/buses/{busId} | Authorized operator | Read/update bus |
| POST | /operator/buses/{busId}/layouts | Authorized operator | Create layout draft |
| POST | /operator/layouts/{layoutId}/validate | Authorized operator | Validate geometry and booking impact |
| POST | /operator/layouts/{layoutId}/publish | Authorized operator | Publish immutable version |
| GET/POST | /operator/routes | Authorized operator | List/create routes |
| GET/POST | /operator/trips | Authorized operator | List/create trips |
| GET | /operator/bookings | Authorized operator | Read own trip bookings |

Every query is scoped to the authenticated user's active operator membership. Client-supplied operator IDs do not establish ownership.

## 7. Payments and webhooks

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| POST | /bookings/{bookingId}/payment-intent | Booking owner | Create provider test-mode intent |
| GET | /payments/{paymentId} | Owner/authorized staff | Read payment state |
| POST | /webhooks/payments/{provider} | Verified provider signature | Process provider event |

Verify signatures, enforce idempotency, validate amount/currency/reference and record event outcomes. No real-money mode until explicitly approved. Do not store card data.

## 8. Administration

| Method | Endpoint | Access | Purpose |
|---|---|---|---|
| GET | /admin/operators/pending | Admin | List pending applications |
| POST | /admin/operators/{operatorId}/decision | Admin | Approve/reject with reason |
| GET | /admin/reports | Admin | Review reports |
| POST | /admin/reports/{reportId}/decision | Admin | Record moderation decision |
| GET | /admin/audit-logs | Admin | Search audit events |

Admin operations require server-side role checks, reason/confirmation where appropriate and immutable audit records.

## 9. Security requirements
Rate-limit authentication, verification, discovery and booking. Validate request schemas and lengths. Use parameterized queries. Apply CSRF protections for cookie sessions and narrow CORS. Prevent IDOR through ownership checks. Redact tokens and personal data from logs. Add contract, authorization, concurrency and webhook tests.

## 10. Implementation status
This is a proposed contract. When endpoints are implemented, update with actual schemas, examples, error codes and generated API reference links. Do not mark a route live merely because it appears here.
