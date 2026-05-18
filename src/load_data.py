"""Bulk-load CSVs into Postgres using SQLAlchemy + COPY for speed."""
from __future__ import annotations

import logging
import os
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/healthdb"
)


def main() -> None:
    engine = create_engine(DB_URL, future=True)
    files = {
        "providers": DATA_DIR / "providers.csv",
        "patients": DATA_DIR / "patients.csv",
        "appointments": DATA_DIR / "appointments.csv",
    }
    # Load order matters for FKs
    for table in ["providers", "patients", "appointments"]:
        path = files[table]
        log.info("Loading %s from %s …", table, path.name)
        df = pd.read_csv(path)
        df.to_sql(table, engine, if_exists="append", index=False, method="multi", chunksize=5000)
        log.info("  → %d rows", len(df))
    log.info("All tables loaded.")


if __name__ == "__main__":
    main()
