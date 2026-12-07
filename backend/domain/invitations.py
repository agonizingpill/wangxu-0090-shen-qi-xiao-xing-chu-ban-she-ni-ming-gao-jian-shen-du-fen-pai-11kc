"""Reserve one editorial slot; actual replies determine acceptance."""
from typing import Literal

from pydantic import BaseModel, Field

from core.errors import DomainError
from domain import catalog, eligibility


class Offer(BaseModel):
    reader: str = Field(pattern=catalog.Code)
    screening: int = Field(gt=0)


class Response(BaseModel):
    reader: str = Field(pattern=catalog.Code)
    response_ref: str = Field(pattern=catalog.Code)
    decision: Literal["accepted","declined"]


class Withdrawal(BaseModel):
    note_ref: str = Field(pattern=catalog.Code)


def open_offer(conn, paper, offer, actor):
    catalog.manuscript(conn,paper,lock=True)
    reader=catalog.reader(conn,offer.reader,lock=True)
    eligibility.require(conn,paper,reader,offer.screening)
    follow_ups=conn.execute(
        "SELECT count(*) AS n FROM invitations WHERE manuscript=%s AND id>"
        "(SELECT min(id) FROM invitations WHERE manuscript=%s AND stage='declined')",
        (paper,paper)).fetchone()["n"]
    if follow_ups>=1:
        raise DomainError(409,"This cycle allows a single follow-up invitation after a decline")
    busy=conn.execute("SELECT count(*) AS n FROM invitations WHERE reader=%s AND stage IN('sent','accepted','scheduled')",
                      (offer.reader,)).fetchone()["n"]
    if busy>=reader["capacity"]:
        raise DomainError(409,"Reader has no available editorial seat")
    return conn.execute(
        "INSERT INTO invitations(manuscript,reader,screening,invited_by) VALUES(%s,%s,%s,%s) RETURNING *",
        (paper,offer.reader,offer.screening,actor),
    ).fetchone()


def get(conn,ident,*,lock=False):
    row=conn.execute("SELECT * FROM invitations WHERE id=%s"+(" FOR UPDATE" if lock else ""),(ident,)).fetchone()
    if row is None:
        raise DomainError(404,"Blind editorial invitation not found")
    return row


def reply(conn, ident, body):
    invite=get(conn,ident,lock=True)
    if invite["stage"]!="sent" or invite["reader"]!=body.reader:
        raise DomainError(409,"Actual response must come from the invited reader once")
    return conn.execute("UPDATE invitations SET stage=%s,response_ref=%s WHERE id=%s RETURNING *",
                        (body.decision,body.response_ref,ident)).fetchone()


def withdraw(conn, ident, body):
    prior = get(conn, ident, lock=True)
    if prior["stage"] not in {"sent", "accepted"}:
        raise DomainError(409,"Only an unscheduled live invitation can be withdrawn")
    return conn.execute(
        "UPDATE invitations SET stage='withdrawn',withdrawal_ref=%s WHERE id=%s RETURNING *",
        (body.note_ref,ident),
    ).fetchone()
