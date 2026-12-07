CREATE TABLE manuscripts (
    code text PRIMARY KEY, anonymous_title text NOT NULL, abstract text NOT NULL
);
CREATE TABLE sealed_affiliations (
    manuscript text PRIMARY KEY REFERENCES manuscripts(code), organisation text NOT NULL, operator_note text NOT NULL
);
CREATE TABLE readers (
    code text PRIMARY KEY, organisation text NOT NULL, specialties text[] NOT NULL,
    capacity integer NOT NULL CHECK(capacity BETWEEN 1 AND 5)
);
CREATE TABLE exclusions (
    manuscript text NOT NULL REFERENCES manuscripts(code), reader text NOT NULL REFERENCES readers(code),
    PRIMARY KEY(manuscript,reader)
);
