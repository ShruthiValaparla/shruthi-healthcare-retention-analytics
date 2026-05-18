# Healthcare Retention & Churn Analytics Platform

A pure-analytics project demonstrating SQL fluency: window functions, CTEs, dbt modeling, cohort/funnel analysis, and a production-style dashboard.

**🔗 [Live Streamlit](#)** &nbsp;·&nbsp; **📊 [Tableau Public](#)** &nbsp;·&nbsp; **📚 [dbt docs](#)**

## Business problem

A specialty-care clinic with 50K patients across 18 months wants to:
1. Reduce no-show / drop-off across the appointment funnel
2. Identify high-risk-of-churn patients before they disengage
3. Stand up a single source of truth for weekly executive reviews
4. Cut weekly reporting cycle from 2 days to <4 hours

## What this project demonstrates

- **Complex SQL:** CTEs, window functions (`LAG`, `LEAD`, `ROW_NUMBER`, `NTILE`), self-joins, time-window joins
- **dbt:** staging models, marts, sources, tests, documentation
- **Cohort analysis:** retention by signup month
- **Funnel analysis:** appointment booking → confirmation → attendance → follow-up
- **Data quality:** automated tests for nulls, uniqueness, referential integrity, freshness
- **Dashboarding:** Tableau (executive) + Streamlit (interactive)

## Tech stack

- **Database:** PostgreSQL 16 (free, runs in Docker)
- **Modeling:** dbt Core 1.9 (free)
- **BI:** Tableau Public + Streamlit
- **Languages:** SQL · Python (Faker for data generation)

## Repo structure

```
03-healthcare-retention-analytics/
├── README.md
├── requirements.txt
├── docker-compose.yml           # one-command Postgres
├── src/
│   ├── generate_data.py         # synthesises ~50K patients × 18 mo
│   ├── load_data.py             # bulk-loads CSVs into Postgres
│   └── streamlit_app.py         # interactive dashboard
├── sql/
│   ├── 01_schema.sql            # tables + indexes
│   ├── 02_lifecycle_modeling.sql  # CTEs + window funcs
│   ├── 03_cohort_analysis.sql   # retention by signup month
│   ├── 04_funnel.sql            # multi-stage funnel
│   └── 05_data_quality.sql      # audit queries
├── dbt_project/
│   ├── dbt_project.yml
│   ├── profiles.yml
│   ├── models/
│   │   ├── staging/
│   │   │   ├── stg_patients.sql
│   │   │   ├── stg_appointments.sql
│   │   │   └── _staging.yml
│   │   └── marts/
│   │       ├── mart_patient_lifecycle.sql
│   │       ├── mart_cohort_retention.sql
│   │       ├── mart_funnel.sql
│   │       └── _marts.yml
└── dashboards/
    ├── tableau_setup.md
    └── streamlit_screenshots/
```

## Quick start

```bash
# 0. Clone + setup
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 1. Spin up Postgres
docker compose up -d

# 2. Generate synthetic data (~30 sec)
python src/generate_data.py

# 3. Create schema and load
psql postgresql://postgres:postgres@localhost:5432/healthdb -f sql/01_schema.sql
python src/load_data.py

# 4. Run analytical SQL
psql postgresql://postgres:postgres@localhost:5432/healthdb -f sql/02_lifecycle_modeling.sql
psql postgresql://postgres:postgres@localhost:5432/healthdb -f sql/03_cohort_analysis.sql
psql postgresql://postgres:postgres@localhost:5432/healthdb -f sql/04_funnel.sql

# 5. Run dbt
cd dbt_project
dbt deps
dbt run
dbt test
dbt docs generate && dbt docs serve  # browse at localhost:8080

# 6. Streamlit dashboard
cd ..
streamlit run src/streamlit_app.py
```

## Key SQL patterns demonstrated

### Window functions for patient lifecycle
```sql
SELECT
  patient_id,
  appointment_date,
  ROW_NUMBER() OVER (PARTITION BY patient_id ORDER BY appointment_date) AS visit_seq,
  LAG(appointment_date) OVER (PARTITION BY patient_id ORDER BY appointment_date) AS prev_visit,
  appointment_date - LAG(appointment_date) OVER (...) AS days_since_last
FROM appointments;
```

### Cohort retention with time-bucketed rollups
```sql
WITH first_visit AS (
  SELECT patient_id, DATE_TRUNC('month', MIN(appointment_date)) AS cohort
  FROM appointments GROUP BY patient_id
)
SELECT cohort,
       COUNT(DISTINCT patient_id) AS cohort_size,
       COUNT(DISTINCT CASE WHEN ... THEN patient_id END) AS retained_30d
FROM first_visit JOIN appointments USING (patient_id)
GROUP BY cohort;
```

### Multi-stage funnel with conditional aggregation
```sql
SELECT
  cohort_month,
  COUNT(*) AS booked,
  COUNT(*) FILTER (WHERE confirmed_at IS NOT NULL) AS confirmed,
  COUNT(*) FILTER (WHERE attended_at IS NOT NULL) AS attended,
  COUNT(*) FILTER (WHERE followup_booked_at IS NOT NULL) AS followed_up
FROM appointments_funnel
GROUP BY cohort_month;
```

## Tableau Public dashboard

See `dashboards/tableau_setup.md` for step-by-step instructions to:
1. Connect Tableau Public (free) to a Postgres-exported CSV
2. Build the four core views (KPI tiles, cohort heatmap, funnel waterfall, retention curves)
3. Publish to Tableau Public for a shareable URL

## Notes on tooling

I used Claude/Copilot for: Faker boilerplate, the dbt project scaffolding, and Streamlit chart layout. I owned: schema design, the cohort and funnel SQL logic, indexing strategy, dbt test design, and dashboard storytelling.

## License

MIT — synthetic data only, no real PHI.
