{{ config(materialized='view') }}

-- Cleaned appointment fact table. One row per appointment with funnel timestamps
-- and derived flags for downstream marts.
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
    -- Funnel flags
    (booked_at IS NOT NULL)::int AS is_booked,
    (CASE WHEN confirmed_at = '' THEN NULL ELSE confirmed_at::date END IS NOT NULL)::int AS is_confirmed,
    (CASE WHEN attended_at = '' THEN NULL ELSE attended_at::date END IS NOT NULL)::int AS is_attended,
    (CASE WHEN followup_booked_at = '' THEN NULL ELSE followup_booked_at::date END IS NOT NULL)::int AS has_followup,
    -- Timing
    DATE_TRUNC('month', appointment_date::date)::date AS appt_month,
    (appointment_date::date - booked_at::date) AS days_lead_time
FROM {{ source('raw', 'appointments') }}
WHERE appointment_date IS NOT NULL