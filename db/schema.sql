-- PostgreSQL source of truth. The local SQLite adapter uses the same logical schema.
CREATE TABLE IF NOT EXISTS customers (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, language TEXT NOT NULL,
    do_not_call INTEGER NOT NULL DEFAULT 0 CHECK(do_not_call IN (0,1))
);
CREATE TABLE IF NOT EXISTS technicians (id TEXT PRIMARY KEY, name TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS visits (
    id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
    visit_date TEXT NOT NULL, technician_id TEXT NOT NULL REFERENCES technicians(id),
    slot TEXT NOT NULL CHECK(slot IN ('09:00–11:00','11:00–13:00','14:00–16:00','16:00–18:00')),
    status TEXT NOT NULL CHECK(status IN ('booked','confirmed','hold','cancelled','rescheduled','waiting_confirmed')),
    problem TEXT, landmark TEXT, preferred_slot TEXT, reason TEXT NOT NULL DEFAULT ''
);
-- Held/booked slots remain reserved. Cancelled appointments release their slot.
CREATE UNIQUE INDEX IF NOT EXISTS uq_active_technician_slot
  ON visits(visit_date, technician_id, slot) WHERE status <> 'cancelled';
CREATE TABLE IF NOT EXISTS waiting_list (
    id TEXT PRIMARY KEY, customer_id TEXT NOT NULL REFERENCES customers(id),
    preferred_slot TEXT NOT NULL, priority INTEGER NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('waiting','assigned')), assigned_visit_id TEXT REFERENCES visits(id),
    problem TEXT NOT NULL, landmark TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS call_responses (
    run_id TEXT PRIMARY KEY, visit_id TEXT NOT NULL REFERENCES visits(id),
    keypress TEXT, answered INTEGER NOT NULL, transcript TEXT NOT NULL,
    outcome TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS released_slots (
    visit_date TEXT NOT NULL, technician_id TEXT NOT NULL REFERENCES technicians(id), slot TEXT NOT NULL,
    PRIMARY KEY(visit_date, technician_id, slot)
);
CREATE TABLE IF NOT EXISTS audit_outbox (
    run_id TEXT PRIMARY KEY REFERENCES call_responses(run_id),
    payload TEXT NOT NULL, delivered INTEGER NOT NULL DEFAULT 0
);
