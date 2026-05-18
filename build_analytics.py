import sqlalchemy as sa

engine = sa.create_engine('postgresql://postgres:postgres@localhost:5432/healthdb')
conn = engine.connect()

print("Creating staging views...")

# stg_patients
conn.execute(sa.text("""
DROP VIEW IF EXISTS public.stg_patients CASCADE;
CREATE VIEW public.stg_patients AS
SELECT
    patient_id,
    first_name || ' ' || last_name AS patient_name,
    email,
    date_of_birth::date,
    EXTRACT(YEAR FROM AGE(CURRENT_DATE, date_of_birth::date))::int AS age,
    CASE
        WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, date_of_birth::date)) < 18 THEN 'Pediatric'
        WHEN EXTRACT(YEAR FROM AGE(CURRENT_DATE, date_of_birth::date)) < 65 THEN 'Adult'
        ELSE 'Senior'
    END AS age_band,
    gender,
    zip_code,
    insurance_type,
    signup_date::date,
    DATE_TRUNC('month', signup_date::date)::date AS signup_cohort_month
FROM public.patients
WHERE signup_date IS NOT NULL;
"""))
print("✅ stg_patients created")

# stg_appointments
conn.execute(sa.text("""
DROP VIEW IF EXISTS public.stg_appointments CASCADE;
CREATE VIEW public.stg_appointments AS
SELECT
    appointment_id,
    patient_id,
    provider_id,
    appointment_date::date,
    booked_at::date,
    CASE WHEN confirmed_at = '' THEN NULL ELSE confirmed_at::date END AS confirmed_at,
    CASE WHEN attended_at = '' THEN NULL ELSE attended_at::date END AS attended_at,
    CASE WHEN followup_booked_at = '' THEN NULL ELSE followup_booked_at::date END AS followup_booked_at,
    status,
    (booked_at IS NOT NULL)::int AS is_booked,
    (CASE WHEN confirmed_at = '' THEN NULL ELSE confirmed_at::date END IS NOT NULL)::int AS is_confirmed,
    (CASE WHEN attended_at = '' THEN NULL ELSE attended_at::date END IS NOT NULL)::int AS is_attended,
    (CASE WHEN followup_booked_at = '' THEN NULL ELSE followup_booked_at::date END IS NOT NULL)::int AS has_followup,
    DATE_TRUNC('month', appointment_date::date)::date AS appt_month,
    (appointment_date::date - booked_at::date) AS days_lead_time
FROM public.appointments
WHERE appointment_date IS NOT NULL;
"""))
print("✅ stg_appointments created")

print("\nCreating marts...")

# mart_patient_lifecycle
conn.execute(sa.text("""
DROP TABLE IF EXISTS public.mart_patient_lifecycle CASCADE;
CREATE TABLE public.mart_patient_lifecycle AS
WITH base AS (
    SELECT a.*, p.patient_name, p.age_band, p.gender, p.insurance_type, p.signup_date
    FROM public.stg_appointments a
    JOIN public.stg_patients p USING (patient_id)
)
SELECT *,
    ROW_NUMBER() OVER (PARTITION BY patient_id ORDER BY appointment_date) AS visit_seq,
    LAG(appointment_date) OVER (PARTITION BY patient_id ORDER BY appointment_date) AS prev_appt_date,
    appointment_date - LAG(appointment_date) OVER (PARTITION BY patient_id ORDER BY appointment_date) AS days_since_prev,
    appointment_date - signup_date AS days_since_signup,
    COUNT(*) OVER (PARTITION BY patient_id) AS lifetime_visits,
    SUM(is_attended) OVER (PARTITION BY patient_id) AS lifetime_attended,
    MAX(appointment_date) OVER (PARTITION BY patient_id) AS last_visit_date,
    CASE WHEN (SELECT MAX(appointment_date) FROM public.stg_appointments) - MAX(appointment_date) FILTER (WHERE is_attended = 1) OVER (PARTITION BY patient_id) > 90 THEN 1 ELSE 0 END AS is_churned
FROM base;
"""))
print("✅ mart_patient_lifecycle created")

# mart_cohort_retention
conn.execute(sa.text("""
DROP TABLE IF EXISTS public.mart_cohort_retention CASCADE;
CREATE TABLE public.mart_cohort_retention AS
WITH cohorts AS (
    SELECT patient_id, signup_cohort_month AS cohort_month FROM public.stg_patients
),
visits AS (
    SELECT DISTINCT patient_id, DATE_TRUNC('month', appointment_date)::date AS visit_month
    FROM public.stg_appointments WHERE is_attended = 1
),
expanded AS (
    SELECT f.cohort_month, f.patient_id, v.visit_month,
        (EXTRACT(YEAR FROM v.visit_month) - EXTRACT(YEAR FROM f.cohort_month)) * 12 +
        (EXTRACT(MONTH FROM v.visit_month) - EXTRACT(MONTH FROM f.cohort_month)) AS months_since_cohort
    FROM cohorts f JOIN visits v USING (patient_id)
),
cohort_size AS (
    SELECT cohort_month, COUNT(*) AS n_patients FROM cohorts GROUP BY cohort_month
)
SELECT e.cohort_month, e.months_since_cohort, COUNT(DISTINCT e.patient_id) AS retained_patients,
    cs.n_patients AS cohort_size,
    ROUND(100.0 * COUNT(DISTINCT e.patient_id) / cs.n_patients, 2) AS retention_pct
FROM expanded e JOIN cohort_size cs ON cs.cohort_month = e.cohort_month
WHERE e.months_since_cohort BETWEEN 0 AND 12
GROUP BY e.cohort_month, e.months_since_cohort, cs.n_patients
ORDER BY e.cohort_month, e.months_since_cohort;
"""))
print("✅ mart_cohort_retention created")

# mart_funnel
conn.execute(sa.text("""
DROP TABLE IF EXISTS public.mart_funnel CASCADE;
CREATE TABLE public.mart_funnel AS
SELECT appt_month,
    COUNT(*) AS booked,
    SUM(is_confirmed) AS confirmed,
    SUM(is_attended) AS attended,
    SUM(has_followup) AS followed_up,
    ROUND(100.0 * SUM(is_confirmed)::numeric / NULLIF(COUNT(*), 0), 2) AS pct_confirmed,
    ROUND(100.0 * SUM(is_attended)::numeric / NULLIF(SUM(is_confirmed), 0), 2) AS pct_attended,
    ROUND(100.0 * SUM(has_followup)::numeric / NULLIF(SUM(is_attended), 0), 2) AS pct_followup,
    ROUND(100.0 * SUM(has_followup)::numeric / NULLIF(COUNT(*), 0), 2) AS pct_end_to_end
FROM public.stg_appointments
GROUP BY appt_month
ORDER BY appt_month;
"""))
print("✅ mart_funnel created")

conn.commit()
print("\n✅ All analytics tables and views created successfully!")
