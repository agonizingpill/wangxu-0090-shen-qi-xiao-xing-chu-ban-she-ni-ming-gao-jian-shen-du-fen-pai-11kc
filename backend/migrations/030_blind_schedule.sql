CREATE TABLE blind_schedules (
    invitation bigint PRIMARY KEY REFERENCES invitations(id),
    manuscript text UNIQUE NOT NULL REFERENCES manuscripts(code), docket text UNIQUE NOT NULL,
    signed_by text NOT NULL, signed_at timestamptz NOT NULL DEFAULT now()
);
