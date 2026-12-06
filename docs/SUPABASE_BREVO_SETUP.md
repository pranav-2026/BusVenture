# Supabase PostgreSQL, email OTP and Brevo ticket emails

This change keeps BusVenture's existing SQLAlchemy application tables in PostgreSQL and uses Supabase Auth only for verified email identities. The existing integer `user.id` primary key, bookings, payments, operator approval states and admin roles remain the application's source of truth.

## Personal sender address without a custom domain

Brevo lets you verify a sender address by receiving a verification code. However, a free mailbox domain such as Gmail, Yahoo or Outlook cannot be authenticated with SPF/DKIM/DMARC. Brevo warns that free sender addresses may be rewritten to a Brevo sending domain and can be rejected or sent to spam by Gmail, Yahoo and Microsoft. A verified personal sender does **not** guarantee reliable delivery or a visible personal From address. For dependable production OTP and ticket delivery, use a domain you control and authenticate it in Brevo. Without a domain, test delivery to multiple mailbox providers and expect possible sender rewriting or spam filtering.

## Supabase project setup

1. Create a Supabase project and keep its database credentials private.
2. In Project Settings -> API, copy the Project URL and publishable key (or legacy anon key). Do not use a service-role/secret key in this application.
3. In Authentication -> URL Configuration, set the Site URL to the final Render HTTPS URL.
4. In Authentication -> Sign In / Providers -> Email, enable email OTP and confirmation. Set OTP expiry to 600 seconds (10 minutes) or less.
5. In Authentication -> Emails, edit both **Magic link or OTP** and **Confirm signup** templates to include `{{ .Token }}`, not just `{{ .ConfirmationURL }}`. Example: `Your BusVenture sign-in code is {{ .Token }}`.
6. Keep the per-user resend interval at 60 seconds. Use custom SMTP for real users; Supabase's built-in mail service is for testing.

## Connect Brevo to Supabase Auth (OTP email)

Brevo has separate SMTP and API credentials:

- In Brevo, create a sender and verify it with the email code. Domain authentication is strongly recommended and required for reliable delivery to major mailbox providers.
- In Settings -> SMTP & API -> SMTP, create an **SMTP key**. Do not use the API key as the SMTP password.
- In Supabase -> Authentication -> Emails -> SMTP Settings, enable custom SMTP:
  - Host: `smtp-relay.brevo.com`
  - Port: `587` (STARTTLS)
  - Username: the exact SMTP login displayed in Brevo
  - Password: the Brevo SMTP key
  - Sender email/name: the verified sender configured in Brevo
- Save and test an OTP. Supabase custom SMTP defaults to 30 auth emails per hour; Brevo Free separately limits all sends to 300 per day.

## Brevo ticket email setup

The app sends transactional booking confirmations through Brevo's API. Each email includes an HTML ticket and the generated PDF attachment. Create a Brevo API key (not the SMTP key) and configure a verified sender. Store the API key only in Render environment variables.

## Render environment variables

Set these in Render's Environment page; never commit them to Git:

| Variable | Value |
| --- | --- |
| `AUTH_MODE` | `supabase_otp` |
| `DATABASE_URL` | Supabase PostgreSQL connection string |
| `SUPABASE_URL` | Supabase Project URL |
| `SUPABASE_PUBLISHABLE_KEY` | Supabase publishable key (or anon key) |
| `BREVO_API_KEY` | Brevo transactional API key |
| `BREVO_SENDER_EMAIL` | Sender address verified in Brevo |
| `BREVO_SENDER_NAME` | `BusVenture` |
| `BREVO_REPLY_TO` | Optional support/personal email |
| `SECRET_KEY` | Long random Flask session-signing secret |
| `FLASK_ENV` | `production` |
| `SESSION_COOKIE_SECURE` | `true` |

The app normalizes Supabase PostgreSQL URLs to SQLAlchemy's psycopg 3 driver. Never put a database password or key in GitHub or chat.

## Preserve and migrate existing SQLite data

**Do not point Render at a blank Supabase database before copying existing data.** Make a private backup of the SQLite database first. The migration script never modifies the SQLite source and refuses to copy into a PostgreSQL database containing application rows. It copies recognized model tables in foreign-key order, keeps integer IDs and password hashes, and resets PostgreSQL identity sequences.

Run the script in a trusted environment containing the source checkout, a SQLite backup and the Supabase PostgreSQL connection string:

```bash
export SOURCE_SQLITE_PATH=/secure/path/busventure-backup.db
export DATABASE_URL='postgresql://...Supabase connection string...'
python scripts/migrate_sqlite_to_postgres.py
```

It creates the current model schema, then copies data. Unknown source tables or a non-empty destination cause it to stop. Compare the printed counts with the source backup. Keep the backup unchanged until the migrated app has been verified.

For a new empty database with no existing SQLite records, set Render's `DATABASE_URL` and run `flask --app run.py init-db` once from the Render Shell. For an existing PostgreSQL schema receiving this release, run `flask --app run.py upgrade-schema` to add the Supabase UID and ticket-email tracking columns.

## Safeguards

- Existing local user IDs and foreign keys remain unchanged. `user.supabase_uid` is only an external identity mapping.
- Existing accounts link only after successful OTP verification for the same email. Existing role/status/password hashes are not overwritten.
- New registration can create only passenger or operator profiles. New operators are `pending`; admin accounts cannot self-register.
- Suspended/rejected users cannot sign in. Password login is bypassed when `AUTH_MODE=supabase_otp`.
- Supabase access/refresh tokens are not stored in Flask's browser cookie.
- Payment is committed before email is attempted. Email failure does not undo the booking; passengers can download the PDF or retry the email.
- Payments remain simulated; this does not enable real payment processing.
- Brevo Free includes 300 sends/day and Brevo branding. OTP and ticket emails share the account allowance.
- No external account is connected and no secret is configured by this code change. Configure Supabase, Brevo and Render only after reviewing and merging the PR.
