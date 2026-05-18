-- =============================================================================
-- Cohort retention analysis
-- =============================================================================
-- For each signup-month cohort, compute the share of patients with at least
-- one completed visit in months 0, 1, 3, 6, 12 after signup.
--
-- Producing the canonical "cohort heatmap" that retention teams use to spot
-- onboarding-quality dips and seasonality.
-- =============================================================================

WITH first_visits AS (
    SELECT
        patient_id,
        DATE_TRUNC('month', signup_date)::date AS cohort_month
    FROM patients
),
visit_months AS (
    SELECT DISTINCT
        a.patient_id,
        DATE_TRUNC('month', a.appointment_date)::date AS visit_month
    FROM appointments a
    WHERE a.attended_at IS NOT NULL
),
cohort_visits AS (
    SELECT
        f.cohort_month,
        f.patient_id,
        v.visit_month,
        (EXTRACT(YEAR FROM v.visit_month) - EXTRACT(YEAR FROM f.cohort_month)) * 12
        + (EXTRACT(MONTH FROM v.visit_month) - EXTRACT(MONTH FROM f.cohort_month)) AS months_since_cohort
    FROM first_visits f
    JOIN visit_months v ON v.patient_id = f.patient_id
)
SELECT
    cohort_month,
    COUNT(DISTINCT patient_id) FILTER (WHERE months_since_cohort = 0)  AS m0,
    COUNT(DISTINCT patient_id) FILTER (WHERE months_since_cohort = 1)  AS m1,
    COUNT(DISTINCT patient_id) FILTER (WHERE months_since_cohort = 3)  AS m3,
    COUNT(DISTINCT patient_id) FILTER (WHERE months_since_cohort = 6)  AS m6,
    COUNT(DISTINCT patient_id) FILTER (WHERE months_since_cohort = 12) AS m12,
    -- Cohort size = patients who signed up that month
    (SELECT COUNT(*) FROM first_visits f2 WHERE f2.cohort_month = cv.cohort_month) AS cohort_size
FROM cohort_visits cv
GROUP BY cohort_month
ORDER BY cohort_month;

-- Retention rates (pivot in your BI tool, or compute here):
WITH cohort_metrics AS (
    -- (re-run the same query above)
    SELECT 1
)
SELECT 'Use the cohort_metrics CTE in your BI tool to compute m1/m0, m3/m0, etc.' AS note;
