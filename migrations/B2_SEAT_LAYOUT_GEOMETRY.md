# B2 Schema Migration: geometry_layouts table

## Overview

This document describes the additive schema change introduced by PR #45 (Segment B2 — seat-layout designer).

**New table:** `geometry_layouts`

**Purpose:** Stores versioned bus seat-layout geometry designed by operators through the visual editor at `/operator/seat-layout/<bus_id>`. Each row holds a JSON `data` blob with `components` (id, type, x, y, width, height) and `grid` (rows, cols, spacing, aisle_width, orientation), plus a `version` string and `is_active` flag.

**This is an additive change.** It creates a new table only. It does not alter, drop, or migrate any existing table or data. The legacy `Bus.seat_layout` column (`2+2` / `2+1`) and all existing booking, seat-hold (`SeatHold`), and booked-seat (`BookedSeat`) records are untouched and remain the server-authoritative source for passenger seat selection until a separately reviewed integration promotes geometry layouts into the booking flow.

## Model (app/models.py)

```python
class GeometryLayout(db.Model):
    __tablename__ = 'geometry_layouts'
    id = db.Column(db.Integer, primary_key=True)
    bus_id = db.Column(db.Integer, db.ForeignKey('bus.id'), nullable=False, index=True)
    version = db.Column(db.String(32), nullable=False, default='1.0.0')
    name = db.Column(db.String(100), nullable=False, default='Default Layout')
    description = db.Column(db.String(200), default='')
    data = db.Column(db.Text, nullable=False, default='{}')   # JSON: {components, grid}
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    bus = db.relationship('Bus', backref='geometry_layouts', cascade='all, delete-orphan')
```

## How the table is created

The application does not use Alembic versioned migration files. Schema additions are applied additively via:

```bash
# Fresh database:
flask --app run.py init-db

# Existing database (additive; preserves all existing data):
flask --app run.py upgrade-schema
```

Both commands call `db.create_all()` which creates the `geometry_layouts` table if it does not already exist, then `upgrade_schema()` for additive column changes on existing tables. `geometry_layouts` is a new table, so `db.create_all()` creates it without touching existing tables.

**Before running against any database with real data, take a backup** (`cp instance/busventure.db instance/busventure.db.bak` for SQLite).

## Rollback

Because this change is additive (new table only), rollback options are:

1. **Do nothing (recommended).** Leave the `geometry_layouts` table in place unused. It occupies minimal space and does not affect any existing functionality.
2. **Drop the table** (data in `geometry_layouts` will be lost — no existing bookings/holds reference it):
   ```sql
   DROP TABLE geometry_layouts;
   ```
   After dropping, restart the application; `db.create_all()` will not recreate it unless the model remains. Remove the `GeometryLayout` model class and the `/operator/seat-layout` routes from the codebase to fully revert.
3. **Code-only revert.** Remove the `GeometryLayout` model, the `seat_layout_designer` route, and the `seat_layout.html` template; the unused table remains harmless in the database.

There is no `down` migration because none is needed for an additive new table.

## Production safety

- **Do not run against production without explicit owner approval and a verified backup.**
- This PR intentionally excludes the phone-number uniqueness migration (PR #40 / B1). That migration must be reviewed, backed up, and approved separately before any production execution.
- No production data mutation occurs in this PR.

## Compatibility

- SQLite (development/tests): fully supported via `db.create_all()`.
- PostgreSQL (production target): the table name `geometry_layouts` is not a reserved word; no quoting issues expected. JSON is stored as `TEXT` and serialized/deserialized in the application layer, which is portable across SQLite and PostgreSQL.
