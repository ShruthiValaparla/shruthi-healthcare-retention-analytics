import os
from sqlalchemy import create_engine, text
import pandas as pd

DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/healthdb",
)

print(f"Connecting to: {DB_URL}")
engine = create_engine(DB_URL, future=True)
conn = engine.connect()

# List all tables
result = conn.execute(text("SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name;"))
print("\nTables in public schema:")
for row in result:
    print(f"  {row[0]}.{row[1]}")

# Try to query the mart
try:
    result = conn.execute(text("SELECT COUNT(*) FROM public.mart_patient_lifecycle;"))
    print(f"\nmart_patient_lifecycle count: {result.scalar()}")
except Exception as e:
    print(f"\nError querying mart: {e}")