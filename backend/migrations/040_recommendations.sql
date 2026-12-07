CREATE TABLE recommendations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    manuscript text UNIQUE NOT NULL REFERENCES manuscripts(code),
    screening bigint NOT NULL REFERENCES screenings(id),
    lead text NOT NULL REFERENCES readers(code),
    alternates jsonb NOT NULL,
    rationale jsonb NOT NULL,
    created_by text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
