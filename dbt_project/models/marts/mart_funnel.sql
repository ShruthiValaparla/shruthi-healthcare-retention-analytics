{{ config(materialized='table') }}

-- Monthly funnel mart: booked → confirmed → attended → followed up.
SELECT
    appt_month,
    COUNT(*)                                          AS booked,
    SUM(is_confirmed)                                 AS confirmed,
    SUM(is_attended)                                  AS attended,
    SUM(has_followup)                                 AS followed_up,
    ROUND(100.0 * SUM(is_confirmed)::numeric / NULLIF(COUNT(*), 0),       2) AS pct_confirmed,
    ROUND(100.0 * SUM(is_attended)::numeric  / NULLIF(SUM(is_confirmed),0), 2) AS pct_attended,
    ROUND(100.0 * SUM(has_followup)::numeric / NULLIF(SUM(is_attended),0),  2) AS pct_followup,
    ROUND(100.0 * SUM(has_followup)::numeric / NULLIF(COUNT(*), 0),       2) AS pct_end_to_end
FROM {{ ref('stg_appointments') }}
GROUP BY appt_month
ORDER BY appt_month
