import sqlalchemy as sa
engine = sa.create_engine('postgresql://postgres:postgres@localhost:5432/healthdb')
conn = engine.connect()
for table in ['mart_patient_lifecycle', 'mart_cohort_retention', 'mart_funnel']:
    result = conn.execute(sa.text(f'SELECT COUNT(*) FROM analytics_marts.{table};'))
    count = result.scalar()
    print(f'{table}: {count:,} rows')
    