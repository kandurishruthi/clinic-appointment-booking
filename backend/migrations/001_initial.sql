CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'patient',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE appointment_slots (
    id SERIAL PRIMARY KEY,
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    CHECK (ends_at > starts_at)
);
CREATE INDEX ix_appointment_slots_starts_at ON appointment_slots(starts_at);
CREATE TABLE appointments (
    id SERIAL PRIMARY KEY,
    patient_id INTEGER NOT NULL REFERENCES users(id),
    slot_id INTEGER NOT NULL REFERENCES appointment_slots(id),
    status VARCHAR(20) NOT NULL DEFAULT 'booked',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (status IN ('booked', 'cancelled', 'completed'))
);
CREATE INDEX ix_appointments_patient_id ON appointments(patient_id);
CREATE UNIQUE INDEX uq_appointments_active_slot ON appointments(slot_id) WHERE status = 'booked';
