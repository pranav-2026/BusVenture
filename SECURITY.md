# BusVenture — Security Baseline

## Security objectives
Protect accounts, personal information, operator controls, seat inventory, bookings and payment state against unauthorised access, abuse and data corruption.

## Authentication and accounts
- Use a maintained authentication library and secure password hashing; never implement custom password storage.
- Use secure, HTTP-only, appropriately SameSite cookies for browser sessions.
- Require server-side session validation and rotate/revoke sessions on sensitive account changes.
- Apply per-account and per-IP rate limits to login, registration, OTP and recovery endpoints.
- Do not reveal whether an email or phone number is registered through error messages.
- Verify control of an email/phone before treating it as verified.
- Enforce phone uniqueness in the database when phone identity is enabled; normalise numbers before comparison.
- Disposable-email filtering is a supplementary signal, not a complete security control.

## Authorization
- Deny by default.
- Check role, ownership and resource scope on every protected server operation.
- Never trust role, operator ID, price, seat status or payment status supplied by the client.
- Protect admin endpoints with explicit server-side authorization and audit privileged actions.

## Input and database safety
- Validate request bodies, query parameters, path parameters and uploaded metadata with schemas.
- Use parameterized queries / ORM bindings. Never build SQL by string concatenation with user input.
- Enforce database constraints for uniqueness and booking invariants.
- Limit request size, pagination size and query complexity.

## Booking and payment
- Perform seat holds and booking transitions transactionally.
- Prevent concurrent double booking using database constraints and appropriate locking.
- Expire holds on the server; do not rely on client timers.
- Verify webhook signatures and make webhook processing idempotent.
- Never mark a booking paid based only on a browser redirect.
- Do not store card numbers, CVV or other payment credentials.

## Files and privacy
- Restrict upload type, size and content; do not trust file extensions or client MIME types alone.
- Keep private documents out of public buckets. Avoid collecting sensitive KYC documents until a compliant storage and access model exists.
- Apply least-privilege access and retention limits.
- Never log passwords, OTPs, access tokens, payment secrets or unnecessary personal data.

## Operational security
- Store secrets only in approved secret managers.
- Keep dependencies updated and review security advisories.
- Add security tests for authentication, authorization, input validation, rate limits and booking races.
- Record security-relevant events without leaking secrets.
- Production access, secrets, data changes and deployments require explicit user approval.

## Incident handling
On suspected credential exposure or data compromise: stop the affected workflow, preserve relevant non-sensitive logs, revoke exposed credentials, assess scope, and notify the maintainer. Do not conceal or silently clean up an incident.
