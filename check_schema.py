import sqlalchemy as sa
engine = sa.create_engine('postgresql://postgres:postgres@localhost:5432/healthdb')
conn = engine.connect()
result = conn.execute(sa.text("SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema IN ('public', 'analytics') ORDER BY table_schema, table_name;"))
for row in result:
    print(f'{row[0]}.{row[1]}')