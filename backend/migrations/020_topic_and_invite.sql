CREATE TABLE topic_references (
    code text PRIMARY KEY, synopsis text NOT NULL,
    topic text NOT NULL CHECK(topic IN('history','craft','education'))
);
CREATE TABLE screenings (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, manuscript text NOT NULL REFERENCES manuscripts(code),
    recommendations jsonb NOT NULL, corpus_sha256 char(64) NOT NULL
);
CREATE TABLE invitations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    manuscript text NOT NULL REFERENCES manuscripts(code), reader text NOT NULL REFERENCES readers(code),
    screening bigint NOT NULL REFERENCES screenings(id),
    response_ref text UNIQUE, withdrawal_ref text UNIQUE, invited_by text NOT NULL,
    stage text NOT NULL DEFAULT 'sent' CHECK(stage IN('sent','accepted','declined','withdrawn','scheduled'))
);
CREATE UNIQUE INDEX one_live_invitation ON invitations(manuscript) WHERE stage IN('sent','accepted','scheduled');
