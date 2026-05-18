-- =============================================================================
-- Data quality audit
-- =============================================================================
-- A battery of checks an analyst would run before trusting a downstream report.
-- Each query should return ZERO rows in a healthy dataset; non-zero indicates
-- a problem to investigate.
-- =============================================================================

-- 1. Orphan appointments (patient_id not in patients)
SELECT 'orphan_patient' AS check_name, COUNT(*) AS bad_rows
FROM appointments a
LEFT JOIN patients p USING (patient_id)
WHERE p.patient_id IS NULL;

-- 2. Orphan appointments (provider_id not in providers)
SELECT 'orphan_provider' AS check_name, COUNT(*) AS bad_rows
FROM appointments a
LEFT JOIN providers pr USING (provider_id)
WHERE pr.provider_id IS NULL;

-- 3. Funnel ordering: confirmed_at must not precede booked_at
SELECT 'confirmed_before_booked' AS check_name, COUNT(*) AS bad_rows
FROM appointments
WHERE confirmed_at IS NOT NULL AND confirmed_at < booked_at;

-- 4. Funnel ordering: attended_at must equal appointment_date
SELECT 'attended_neq_appt_date' AS check_name, COUNT(*) AS bad_rows
FROM appointments
WHERE attended_at IS NOT NULL AND attended_at <> appointment_date;

-- 5. Funnel ordering: followup_booked_at must be after attended_at
SELECT 'followup_before_attendance' AS check_name, COUNT(*) AS bad_rows
FROM appointments
WHERE followup_booked_at IS NOT NULL
  AND attended_at IS NOT NULL
  AND followup_booked_at < attended_at;

-- 6. Status semantic check: completed must have attended_at
SELECT 'completed_without_attended_at' AS check_name, COUNT(*) AS bad_rows
FROM appointments
WHERE status = 'completed' AND attended_at IS NULL;

-- 7. Patient signup must precede their first appointment
SELECT 'first_appt_before_signup' AS check_name, COUNT(*) AS bad_rows
FROM (
    SELECT patient_id, MIN(appointment_date) AS first_appt
    FROM appointments GROUP BY patient_id
) t
JOIN patients p USING (patient_id)
WHERE t.first_appt < p.signup_date;

-- 8. Duplicate appointment_ids (should be empty due to PK)
SELECT 'duplicate_appt_id' AS check_name, COUNT(*) AS bad_rows
FROM (SELECT appointment_id, COUNT(*) c FROM appointments GROUP BY appointment_id HAVING COUNT(*) > 1) t;
