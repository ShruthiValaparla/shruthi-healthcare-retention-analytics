-- =============================================================================
-- Multi-stage appointment funnel
-- =============================================================================
-- Booked → Confirmed → Attended → Follow-up booked
-- Computes stage-level dropoffs and conversion rates per appointment-month.
-- =============================================================================

WITH funnel AS (
    SELECT
        DATE_TRUNC('month', appointment_date)::date AS appt_month,
        COUNT(*)                                                          AS booked,
        COUNT(*) FILTER (WHERE confirmed_at        IS NOT NULL)           AS confirmed,
        COUNT(*) FILTER (WHERE attended_at         IS NOT NULL)           AS attended,
        COUNT(*) FILTER (WHERE followup_booked_at  IS NOT NULL)           AS followed_up
    FROM appointments
    GROUP BY 1
)
SELECT
    appt_month,
    booked,
    confirmed,
    attended,
    followed_up,
    ROUND(100.0 * confirmed   / NULLIF(booked, 0),    2) AS pct_confirmed,
    ROUND(100.0 * attended    / NULLIF(confirmed, 0), 2) AS pct_attended,
    ROUND(100.0 * followed_up / NULLIF(attended, 0),  2) AS pct_followed_up,
    -- End-to-end conversion: booked → followed up
    ROUND(100.0 * followed_up / NULLIF(booked, 0),    2) AS pct_end_to_end
FROM funnel
ORDER BY appt_month;
