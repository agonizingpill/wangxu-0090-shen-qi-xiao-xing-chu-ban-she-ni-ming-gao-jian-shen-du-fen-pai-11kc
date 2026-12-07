"""Rank a lead reviewer and alternates from topic screens, sign-offs, and replies."""
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

from core.errors import DomainError
from domain import catalog, topic_model

MIN_PROBABILITY = .58
FOLLOW_UP_INVITES = 1


class Request(BaseModel):
    screening: int = Field(gt=0)


def _seats_in_use(conn):
    rows = conn.execute(
        "SELECT reader,count(*) AS used FROM invitations "
        "WHERE stage IN('sent','accepted','scheduled') GROUP BY reader").fetchall()
    return {row["reader"]: row["used"] for row in rows}


def _signed_same_topic(conn, topic):
    rows = conn.execute(
        "SELECT i.reader,s.docket,s.manuscript,s.signed_at::text AS signed_at "
        "FROM blind_schedules s JOIN invitations i ON i.id=s.invitation "
        "WHERE (SELECT sc.recommendations->'ranked'->0->>'topic' FROM screenings sc "
        "WHERE sc.manuscript=s.manuscript ORDER BY sc.id DESC LIMIT 1)=%s "
        "ORDER BY i.reader,s.signed_at,s.docket", (topic,)).fetchall()
    signed = {}
    for row in rows:
        signed.setdefault(row["reader"], []).append(
            {"docket": row["docket"], "manuscript": row["manuscript"], "signed_at": row["signed_at"]})
    return signed


def _declined(conn, paper):
    rows = conn.execute(
        "SELECT id,reader,response_ref FROM invitations "
        "WHERE manuscript=%s AND stage='declined' ORDER BY id", (paper,)).fetchall()
    declined = {}
    for row in rows:
        declined.setdefault(row["reader"], []).append(
            {"invitation": row["id"], "response_ref": row["response_ref"]})
    return declined


def _follow_ups_left(conn, paper):
    after = conn.execute(
        "SELECT count(*) AS n FROM invitations WHERE manuscript=%s AND id>"
        "(SELECT min(id) FROM invitations WHERE manuscript=%s AND stage='declined')",
        (paper, paper)).fetchone()["n"]
    return max(0, FOLLOW_UP_INVITES - after)


def _rank(conn, paper, screening):
    rank = topic_model.get(conn, screening)
    if rank["manuscript"] != paper:
        raise DomainError(409, "Topic screen belongs to another manuscript")
    top = rank["recommendations"]["ranked"][0]
    if top["probability"] < MIN_PROBABILITY:
        raise DomainError(409, "Topic match is too uncertain to rank reviewers")
    affiliation = conn.execute(
        "SELECT organisation FROM sealed_affiliations WHERE manuscript=%s", (paper,)).fetchone()
    blocked = {row["reader"] for row in conn.execute(
        "SELECT reader FROM exclusions WHERE manuscript=%s", (paper,)).fetchall()}
    seats, signed, declined = _seats_in_use(conn), _signed_same_topic(conn, top["topic"]), _declined(conn, paper)
    candidates, excluded = [], []
    for reader in conn.execute("SELECT * FROM readers ORDER BY code").fetchall():
        code = reader["code"]
        if reader["organisation"] == affiliation["organisation"]:
            excluded.append({"reader": code, "reason": "same_organisation"})
        elif code in blocked:
            excluded.append({"reader": code, "reason": "registered_exclusion"})
        elif top["topic"] not in reader["specialties"]:
            excluded.append({"reader": code, "reason": "specialty_mismatch"})
        elif code in declined:
            excluded.append({"reader": code, "reason": "declined_this_cycle", "declines": declined[code]})
        elif reader["capacity"] - seats.get(code, 0) < 1:
            excluded.append({"reader": code, "reason": "no_available_seat", "capacity": reader["capacity"]})
        else:
            prior = signed.get(code, [])
            candidates.append({"reader": code, "same_topic_signoffs": prior,
                               "signoff_count": len(prior), "newcomer": not prior,
                               "free_seats": reader["capacity"] - seats.get(code, 0),
                               "capacity": reader["capacity"]})
    candidates.sort(key=lambda c: (-c["signoff_count"], c["reader"]))
    if not candidates:
        raise DomainError(409, "No eligible reader matches this topic screen")
    for place, candidate in enumerate(candidates, 1):
        candidate.update(rank=place, role="lead" if place == 1 else "alternate")
    return {"topic": top["topic"], "probability": top["probability"],
            "screening_corpus_sha256": rank["corpus_sha256"],
            "follow_up_invites_remaining": _follow_ups_left(conn, paper),
            "candidates": candidates, "excluded": excluded}


def _find(conn, paper):
    return conn.execute("SELECT * FROM recommendations WHERE manuscript=%s", (paper,)).fetchone()


def generate(conn, paper, body, actor):
    catalog.manuscript(conn, paper, lock=True)
    existing = _find(conn, paper)
    if existing:
        return existing, False
    if conn.execute("SELECT 1 FROM blind_schedules WHERE manuscript=%s", (paper,)).fetchone():
        raise DomainError(409, "Signed docket already closes this manuscript")
    rationale = _rank(conn, paper, body.screening)
    alternates = [c["reader"] for c in rationale["candidates"][1:]]
    row = conn.execute(
        "INSERT INTO recommendations(manuscript,screening,lead,alternates,rationale,created_by) "
        "VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(manuscript) DO NOTHING RETURNING *",
        (paper, body.screening, rationale["candidates"][0]["reader"],
         Jsonb(alternates), Jsonb(rationale), actor)).fetchone()
    if row is None:
        return _find(conn, paper), False
    return row, True


def get(conn, paper):
    row = _find(conn, paper)
    if row is None:
        raise DomainError(404, "No reviewer recommendation for this manuscript")
    return row
