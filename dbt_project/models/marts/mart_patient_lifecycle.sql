{{ config(materialized='table') }}

-- One row per appointment, enriched with patient lifecycle metrics computed
-- via window functions. Used by retention dashboards and the Streamlit app.

WITH base AS (
    SELECT
        a.*,
        p.patient_name,
        p.age_band,
        p.gender,
        p.insurance_type,
        p.signup_date,
        p.signup_cohort_month
    FROM {{ ref('stg_appointments') }} a
    JOIN {{ ref('stg_patients') }} p USING (patient_id)
)

SELECT
    *,
    ROW_NUMBER() OVER (PARTITION BY patient_id ORDER BY appointment_date)         AS visit_seq,
    LAG(appointment_date) OVER (PARTITION BY patient_id ORDER BY appointment_date) AS prev_appt_date,
    appointment_date
        - LAG(appointment_date) OVER (PARTITION BY patient_id ORDER BY appointment_date) AS days_since_prev,
    appointment_date - signup_date                                                AS days_since_signup,
    COUNT(*) OVER (PARTITION BY patient_id)                                       AS lifetime_visits,
    SUM(is_attended) OVER (PARTITION BY patient_id)                               AS lifetime_attended,
    MAX(appointment_date) OVER (PARTITION BY patient_id)                          AS last_visit_date,
    -- Churn flag: no attended visits in the last 90 days of the dataset
    CASE
      WHEN (SELECT MAX(appointment_date) FROM {{ ref('stg_appointments') }})
           - MAX(appointment_date) FILTER (WHERE is_attended = 1)
             OVER (PARTITION BY patient_id) > 90
      THEN 1 ELSE 0
    END AS is_churned
FROM base
