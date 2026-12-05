# Stage 9 schema upgrade

Run from the project root after backing up the SQLite database:

```bash
flask --app run.py upgrade-schema
```

The command uses SQLAlchemy `create_all()` for the new `fraud_alert` and `platform_setting` tables, then adds missing `audit_log` and `commission_rule` columns and indexes. It is additive and does not drop tables or rows. Do not execute an `ALTER TABLE` manually if the columns already exist. Keep a dated database backup before upgrading. For production deployments, generate and review a versioned Flask-Migrate/Alembic migration before applying schema changes.
