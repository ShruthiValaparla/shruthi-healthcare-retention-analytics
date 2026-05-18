{{ config(materialized='view') }}

-- Cleaned, typed patient dimension. One row per patient.
SELECT
    patient_id,
    INITCAP(first_name || ' ' || last_name)              AS patient_name,
    LOWER(email)                                         AS email,
    date_of_birth::date,
    EXTRACT(YEAR FROM AGE(CURRENT_DATE, date_of_birth::date))::int AS age,
    CASE
        WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, date_of_birth::date)) < 18 THEN 'Pediatric'
        WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, date_of_birth::date)) < 65 THEN 'Adult'
        ELSE 'Senior'
    END                                                  AS age_band,
    gender,
    zip_code,
    insurance_type,
    signup_date::date,
    DATE_TRUNC('month', signup_date::date)::date        AS signup_cohort_month
FROM {{ source('raw', 'patients') }}
WHERE signup_date IS NOT NULL