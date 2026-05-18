{{ config(materialized='table') }}

-- Cohort retention table: one row per (cohort_month, months_since_cohort)
-- with retained patient counts. Drives the cohort heatmap.

WITH first_visit AS (
    SELECT patient_id, signup_cohort_month AS cohort_month
    FROM {{ ref('stg_patients') }}
),
visits AS (
    SELECT DISTINCT patient_id, DATE_TRUNC('month', appointment_date)::date AS visit_month
    FROM {{ ref('stg_appointments') }}
    WHERE is_attended = 1
),
expanded AS (
    SELECT
        f.cohort_month,
        f.patient_id,
        v.visit_month,
        (EXTRACT(YEAR FROM v.visit_month) - EXTRACT(YEAR FROM f.cohort_month)) * 12
        + (EXTRACT(MONTH FROM v.visit_month) - EXTRACT(MONTH FROM f.cohort_month)) AS months_since_cohort
    FROM first_visit f
    JOIN visits v USING (patient_id)
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS n_patients
    FROM first_visit
    GROUP BY cohort_month
)
SELECT
    e.cohort_month,
    e.months_since_cohort,
    COUNT(DISTINCT e.patient_id)                                AS retained_patients,
    cs.n_patients                                                AS cohort_size,
    ROUND(100.0 * COUNT(DISTINCT e.patient_id) / cs.n_patients, 2) AS retention_pct
FROM expanded e
JOIN cohort_size cs USING (cohort_month)
WHERE e.months_since_cohort BETWEEN 0 AND 12
GROUP BY e.cohort_month, e.months_since_cohort, cs.n_patients
ORDER BY e.cohort_month, e.months_since_cohort
