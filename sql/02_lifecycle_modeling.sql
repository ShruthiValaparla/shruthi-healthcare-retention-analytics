-- =============================================================================
-- Patient lifecycle modeling — window functions, CTEs, time-window joins
-- =============================================================================
-- Produces a denormalised patient_lifecycle view that downstream marts use.
-- Each row = one appointment, with per-patient lifecycle metrics computed via
-- window functions:
--   visit_seq         : 1-indexed appointment number for that patient
--   prev_appt_date    : previous appointment date (NULL for first visit)
--   days_since_prev   : gap to previous appointment in days
--   days_since_signup : tenure at the time of the appointment
--   total_visits      : final lifetime visit count for this patient (windowed)
-- =============================================================================

DROP MATERIALIZED VIEW IF EXISTS patient_lifecycle CASCADE;

CREATE MATERIALIZED VIEW patient_lifecycle AS
WITH base AS (
    SELECT
        a.appointment_id,
        a.patient_id,
        a.provider_id,
        a.appointment_date,
        a.status,
        a.booked_at,
        a.confirmed_at,
        a.attended_at,
        a.followup_booked_at,
        p.signup_date,
        p.insurance_type,
        p.gender,
        p.zip_code,
        pr.specialty
    FROM appointments a
    JOIN patients p   USING (patient_id)
    JOIN providers pr ON pr.provider_id = a.provider_id
)
SELECT
    *,
    ROW_NUMBER() OVER (PARTITION BY patient_id ORDER BY appointment_date)        AS visit_seq,
    LAG(appointment_date) OVER (PARTITION BY patient_id ORDER BY appointment_date) AS prev_appt_date,
    appointment_date
        - LAG(appointment_date) OVER (PARTITION BY patient_id ORDER BY appointment_date) AS days_since_prev,
    appointment_date - signup_date AS days_since_signup,
    COUNT(*) OVER (PARTITION BY patient_id)                                       AS total_visits,
    MAX(appointment_date) OVER (PARTITION BY patient_id)                          AS last_visit_date
FROM base;

CREATE INDEX idx_pl_patient ON patient_lifecycle (patient_id);
CREATE INDEX idx_pl_date    ON patient_lifecycle (appointment_date);

-- Quick sanity checks
SELECT
    'patient_lifecycle' AS tbl,
    COUNT(*)             AS rows,
    COUNT(DISTINCT patient_id) AS patients,
    MIN(appointment_date), MAX(appointment_date)
FROM patient_lifecycle;
