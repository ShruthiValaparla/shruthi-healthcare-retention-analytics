# Tableau Public dashboard — setup guide

Tableau Public is free. It does NOT support live database connections, so the
flow is: export your dbt mart tables to CSV → import into Tableau Public →
build views → publish.

## 1. Export the marts to CSV

```bash
psql postgresql://postgres:postgres@localhost:5432/healthdb -c \
  "\copy (SELECT * FROM analytics_marts.mart_patient_lifecycle) TO 'mart_patient_lifecycle.csv' CSV HEADER"

psql ... -c "\copy (SELECT * FROM analytics_marts.mart_cohort_retention) TO 'mart_cohort_retention.csv' CSV HEADER"

psql ... -c "\copy (SELECT * FROM analytics_marts.mart_funnel) TO 'mart_funnel.csv' CSV HEADER"
```

## 2. Open Tableau Public Desktop (free download)

1. Connect → Text File → pick `mart_patient_lifecycle.csv`
2. Drag in the other two CSVs and create relationships:
   - `mart_funnel` ↔ `mart_patient_lifecycle` on `appt_month`
   - `mart_cohort_retention` is standalone

## 3. Build the four core views

### View 1 — Executive KPI tiles
- Sheet 1: SUM(`is_attended`) / COUNT(*) → Attendance rate
- Sheet 2: SUM(`is_churned`) / COUNTD(`patient_id`) → Churn rate
- Sheet 3: COUNTD(`patient_id`) → Active patients
- Sheet 4: COUNT(*) → Total appointments

### View 2 — Cohort retention heatmap (the hero chart)
- Rows: `cohort_month`
- Columns: `months_since_cohort`
- Color: AVG(`retention_pct`) — sequential blue
- Text: AVG(`retention_pct`) → format as %
- Filter: `months_since_cohort` ≤ 12

### View 3 — Funnel waterfall
- Use `mart_funnel`
- Stacked bar with stages: Booked, Confirmed, Attended, Follow-up
- Show pct labels

### View 4 — Churn by segment (interactive)
- Bar chart with `age_band` / `insurance_type` parameter switch

## 4. Combine into a dashboard

- New Dashboard → 1200×800
- KPI tiles row at top, heatmap dominates middle, funnel + segment side by side at bottom
- Add a global date filter

## 5. Publish

File → Save to Tableau Public As → sign in → public URL appears.
Add the URL to your project README and the portfolio website.

## Tips

- Use a 6-color sequential palette for the heatmap (avoid traffic-light reds; this is healthcare)
- Add tooltips that show patient count alongside %
- A subtitle stating "synthetic data, not real PHI" is professional and protects you
