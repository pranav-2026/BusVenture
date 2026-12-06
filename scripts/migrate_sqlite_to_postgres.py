"""One-time, non-destructive SQLite -> Supabase PostgreSQL data copy."""
import os
from pathlib import Path

from sqlalchemy import MetaData, create_engine, func, inspect, select, text

from app import create_app
from app.extensions import db


def main():
    source_path = Path(os.environ.get("SOURCE_SQLITE_PATH", "")).expanduser()
    if not source_path.is_file():
        raise SystemExit("Set SOURCE_SQLITE_PATH to an existing SQLite backup file.")
    target_url = os.environ.get("DATABASE_URL", "")
    if not target_url.startswith(("postgresql://", "postgres://", "postgresql+psycopg://")):
        raise SystemExit("DATABASE_URL must point to Supabase PostgreSQL.")
    app = create_app()
    source_engine = create_engine(f"sqlite:///{source_path.resolve().as_posix()}")
    with app.app_context():
        target_engine = db.engine
        db.create_all()
        source_meta = MetaData()
        source_meta.reflect(bind=source_engine)
        model_tables = {table.name: table for table in db.metadata.sorted_tables}
        unknown = set(source_meta.tables) - set(model_tables) - {"alembic_version"}
        if unknown:
            raise SystemExit("Unrecognized source tables; stopped to avoid omitting data: "
                             + ", ".join(sorted(unknown)))
        with target_engine.connect() as check_conn:
            target_names = set(inspect(target_engine).get_table_names())
            for table in db.metadata.sorted_tables:
                if table.name in target_names:
                    count = check_conn.execute(select(func.count()).select_from(table)).scalar_one()
                    if count:
                        raise SystemExit(f"Target table {table.name} is not empty. No rows copied.")
        copied = {}
        with source_engine.connect() as source_conn, target_engine.begin() as target_conn:
            for target_table in db.metadata.sorted_tables:
                source_table = source_meta.tables.get(target_table.name)
                if source_table is None:
                    continue
                common = [col.name for col in target_table.columns if col.name in source_table.c]
                if not common:
                    continue
                batch, count = [], 0
                for row in source_conn.execute(select(source_table)).mappings():
                    batch.append({name: row[name] for name in common})
                    if len(batch) >= 500:
                        target_conn.execute(target_table.insert(), batch)
                        count += len(batch)
                        batch.clear()
                if batch:
                    target_conn.execute(target_table.insert(), batch)
                    count += len(batch)
                copied[target_table.name] = count
            if target_engine.dialect.name == "postgresql":
                quote = target_engine.dialect.identifier_preparer.quote
                for table in db.metadata.sorted_tables:
                    keys = list(table.primary_key.columns)
                    if len(keys) != 1:
                        continue
                    col = keys[0]
                    target_conn.execute(text(
                        "SELECT setval(pg_get_serial_sequence(:table_name, :column_name), "
                        f"COALESCE(MAX({quote(col.name)}), 1), MAX({quote(col.name)}) IS NOT NULL) "
                        f"FROM {quote(table.name)}"
                    ), {"table_name": table.name, "column_name": col.name})
        print("Migration completed. SQLite source was not modified.")
        for name, count in copied.items():
            print(f"{name}: {count} rows copied")
        print("Compare counts with the source backup before switching Render to PostgreSQL.")


if __name__ == "__main__":
    main()
