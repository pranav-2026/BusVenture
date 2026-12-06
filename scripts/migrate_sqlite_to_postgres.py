"""One-time, non-destructive SQLite -> empty Supabase PostgreSQL copy."""
import os,sys
from sqlalchemy import MetaData,create_engine,inspect,select,text
from app.extensions import db
import app.models  # register all mapped tables


def migrate(source_url,target_url):
    source=create_engine(source_url,future=True); target=create_engine(target_url,pool_pre_ping=True,future=True)
    if source.dialect.name!='sqlite' or target.dialect.name!='postgresql': raise RuntimeError('Use SQLite LEGACY_DATABASE_URL and PostgreSQL DATABASE_URL.')
    metadata=db.metadata; metadata.create_all(target); inspector=inspect(target)
    with target.connect() as conn:
        populated=[n for n in inspector.get_table_names() if n in metadata.tables and conn.execute(text(f'SELECT COUNT(*) FROM "{n}"')).scalar_one()>0]
    if populated: raise RuntimeError('Target application tables are not empty; refusing overwrite: '+', '.join(populated))
    old=MetaData(); old.reflect(bind=source); copied={}
    with target.begin() as conn:
        for table in metadata.sorted_tables:
            if table.name not in old.tables: continue
            old_table=old.tables[table.name]; old_columns=set(old_table.c.keys()); count=0; batch=[]
            with source.connect() as src:
                for row in src.execute(select(old_table)).mappings():
                    values={col.name:row[col.name] for col in table.columns if col.name in old_columns}
                    for col in table.columns:
                        if col.name in values or (col.primary_key and col.autoincrement is True): continue
                        if col.default is not None:
                            default=col.default.arg; values[col.name]=default() if callable(default) else default
                        elif col.nullable or col.server_default is not None: continue
                        else: raise RuntimeError(f'Missing required legacy value: {table.name}.{col.name}')
                    batch.append(values)
                    if len(batch)>=500: conn.execute(table.insert(),batch); count+=len(batch); batch=[]
            if batch: conn.execute(table.insert(),batch); count+=len(batch)
            copied[table.name]=count
        for table in metadata.sorted_tables:
            if 'id' in table.c and table.c.id.primary_key and table.c.id.autoincrement is not False:
                qname=table.name.replace("'","''")
                conn.execute(text(f'''SELECT setval(pg_get_serial_sequence('"{qname}"','id'), COALESCE((SELECT MAX(id) FROM "{table.name}"),1), EXISTS(SELECT 1 FROM "{table.name}"))'''))
    source.dispose(); target.dispose(); return copied


if __name__=='__main__':
    old=os.environ.get('LEGACY_DATABASE_URL'); new=os.environ.get('DATABASE_URL')
    if not old or not new: print('Set LEGACY_DATABASE_URL and DATABASE_URL.',file=sys.stderr); raise SystemExit(2)
    for name,count in migrate(old,new).items(): print(f'{name}: {count} rows')
    print('Migration complete. Source SQLite database was not modified.')
