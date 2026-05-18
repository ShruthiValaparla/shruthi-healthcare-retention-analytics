-- =============================================================================
-- Schema: healthcare retention analytics
-- =============================================================================

DROP TABLE IF EXISTS appointments CASCADE;
DROP TABLE IF EXISTS patients CASCADE;
DROP TABLE IF EXISTS providers CASCADE;

CREATE TABLE providers (
    provider_id     INTEGER     PRIMARY KEY,
    provider_name   TEXT        NOT NULL,
    specialty       TEXT        NOT NULL,
    joined_date     DATE        NOT NULL
);

CREATE TABLE patients (
    patient_id      INTEGER     PRIMARY KEY,
    first_name      TEXT,
    last_name       TEXT,
    email           TEXT,
    date_of_birth   DATE,
    gender          TEXT,
    zip_code        TEXT,
    insurance_type  TEXT,
    signup_date     DATE        NOT NULL
);

CREATE TABLE appointments (
    appointment_id      INTEGER     PRIMARY KEY,
    patient_id          INTEGER     NOT NULL REFERENCES patients(patient_id),
    provider_id         INTEGER     NOT NULL REFERENCES providers(provider_id),
    appointment_date    DATE        NOT NULL,
    booked_at           DATE,
    confirmed_at        DATE,
    attended_at         DATE,
    followup_booked_at  DATE,
    status              TEXT        NOT NULL CHECK (status IN ('completed','no_show','cancelled'))
);

-- Indexes for common access patterns
CREATE INDEX idx_appt_patient_date ON appointments(patient_id, appointment_date);
CREATE INDEX idx_appt_date ON appointments(appointment_date);
CREATE INDEX idx_appt_provider ON appointments(provider_id);
CREATE INDEX idx_patient_signup ON patients(signup_date);
