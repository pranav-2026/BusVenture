# BusVenture: Supabase, PostgreSQL and Brevo setup

This change adds passwordless Supabase email OTP sign-in, PostgreSQL support, and Brevo transactional ticket emails. It does not connect accounts, create secrets, move a live database, or deploy the application.

## What stays the same

- The existing `user.id` remains an integer primary key. All booking, payment, bus, operator, audit and other foreign keys continue to point to it.
- Supabase Auth UUIDs are stored only in the nullable, unique `user.supabase_uid` mapping column.
- Existing names, emails, password hashes, roles, operator approval states, bookings, trips, payments and IDs are copied as application data.
- Admin access is never taken from Supabase user metadata or a public registration form. Public registration can create only passenger or pending operator accounts.
- Flask-Login creates the application session after Supabase verifies the OTP. Supabase access and refresh tokens are not stored in the browser cookie.

## 1. Create Supabase project and PostgreSQL database

1. Create a Supabase project and keep its database password private.
2. In Project Settings → API, copy the Project URL and publishable key (or legacy anon key). Do not put a service-role/secret key in the browser or source code.
3. In Project Settings → Database, copy the PostgreSQL connection string. Prefer the Session Pooler connection string if your hosting environment requires IPv4; use the exact connection details Supabase provides.
4. In Authentication → URL Configuration, set the Site URL to your eventual Render service URL.
5. In Authentication → Providers → Email, enable email OTP and set OTP expiry to 3600 seconds or less. Update the Magic Link / OTP and Confirm signup templates to display `{{ .Token }}` for the six-digit code.

Supabase's built-in email service is for testing and is restricted to project team addresses with a very low sending rate. To send OTPs to real customers, configure custom SMTP in Supabase Authentication → Emails → SMTP Settings.

## 2. Brevo sender and Supabase SMTP

1. Create a Brevo account on the Free plan.
2. Add a sender using your personal email address and complete Brevo's sender verification.
3. In Brevo, open Settings → SMTP & API → SMTP and generate an SMTP key. This SMTP key is different from the Brevo API key used by the booking-ticket email sender.
4. In Supabase Authentication → Emails → SMTP Settings, enable custom SMTP and enter the SMTP host/port, Brevo SMTP login, SMTP key, sender name and the same verified sender address. Use the current SMTP values shown in your Brevo account.
5. Send a test OTP to an address outside your Supabase organization before enabling customer sign-in.

**No-custom-domain limitation:** a personal sender can be verified by email, but domain authentication is strongly recommended and may be required for reliable delivery. Gmail, Yahoo and Microsoft sender rules can cause unauthenticated mail to be rewritten, rejected or sent to spam. A verified sender address alone is not a deliverability guarantee. If Brevo or Supabase rejects the personal sender, the no-custom-domain requirement prevents reliable production OTP delivery; do not launch until the test succeeds.

## 3. Brevo transactional ticket email

After the existing payment flow records a successful payment, the app sends an HTML booking email with a PDF ticket attachment. The PDF includes the booking reference, journey, bus, seats, fare and verification QR code. This project currently uses simulated payments; it does not process real money.

In Brevo, verify the sender and create an API key. The Free plan currently lists 300 email sends per day and includes Brevo branding. Keep the API key private.

## 4. Render environment variables

Add these in Render → your Web Service → Environment. Never commit these values or paste them into ChatGPT.

| Variable | Value |
|---|---|
| `SECRET_KEY` | Long random secret generated privately |
| `FLASK_ENV` | `production` |
| `DATABASE_URL` | Supabase PostgreSQL connection string |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_PUBLISHABLE_KEY` | Supabase publishable key (or `SUPABASE_ANON_KEY`) |
| `BREVO_API_KEY` | Brevo API key for transactional ticket emails |
| `BREVO_SENDER_EMAIL` | Exact verified Brevo sender email |
| `BREVO_SENDER_NAME` | `BusVenture` or chosen display name |

Do not set `SUPABASE_SERVICE_ROLE_KEY` for this feature. The application uses the publishable/anon key for OTP requests and verification.

## 5. Existing SQLite data migration

**Do not point the live app at a blank Supabase database and assume the old data moved.** Back up SQLite first. The migration script copies data into an empty PostgreSQL target, preserving integer IDs and copying columns present in both source and target. It refuses to run if application tables in the target already contain rows. It never deletes or edits the SQLite source.

Run the script in a trusted environment that can access both database URLs:

```bash
LEGACY_DATABASE_URL='sqlite:////absolute/path/to/busventure.db' \
DATABASE_URL='postgresql://...Supabase connection string...' \
python scripts/migrate_sqlite_to_postgres.py
```

Do not upload a database file or connection string to a public repository. If the old SQLite file exists only on a previous hosting service or your computer, export it through that service's secure backup/export process. This repository change cannot access that private file. Verify row counts and sample users/bookings before switching Render to the new database.

For a brand-new empty Supabase database, run `flask init-db` once from the Render shell after setting `DATABASE_URL`. Do not use `init-db` as a substitute for copying old data.

## 6. Deployment order and verification

1. Create Supabase and Brevo accounts and configure the values above yourself.
2. Back up and migrate existing SQLite data to an empty Supabase PostgreSQL database (if there is existing data).
3. Verify user, booking, payment, operator and admin counts and sample records before changing the production database setting.
4. Set Render environment variables, deploy only after you have reviewed and merged the pull request, and test OTP delivery with a non-team email.
5. Test a successful simulated booking and confirm the HTML email arrives with a readable PDF attachment. The booking remains saved if email delivery fails; the passenger can request a retry from the booking page.

The application does not automatically migrate a live database at startup, does not configure Supabase/Brevo dashboards, and does not deploy itself.
