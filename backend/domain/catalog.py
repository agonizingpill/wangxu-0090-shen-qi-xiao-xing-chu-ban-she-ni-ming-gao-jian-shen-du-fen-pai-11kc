"""Keep original affiliations outside the public manuscript description."""
from typing import Literal

from pydantic import BaseModel, Field

from core.errors import DomainError

Code = r"^[A-Z0-9-]{3,30}$"
Topic = Literal["history","craft","education"]


class Submission(BaseModel):
    code: str = Field(pattern=Code)
    anonymous_title: str = Field(min_length=4,max_length=110)
    abstract: str = Field(min_length=15,max_length=1800)
    organisation: str = Field(pattern=Code)
    operator_note: str = Field(pattern=Code)


class Reader(BaseModel):
    code: str = Field(pattern=Code)
    organisation: str = Field(pattern=Code)
    specialties: list[Topic] = Field(min_length=1,max_length=3)
    capacity: int = Field(ge=1,le=5)


def submit(conn, body):
    row = conn.execute(
        "INSERT INTO manuscripts VALUES(%s,%s,%s) RETURNING *",
        (body.code,body.anonymous_title,body.abstract),
    ).fetchone()
    conn.execute("INSERT INTO sealed_affiliations VALUES(%s,%s,%s)",(body.code,body.organisation,body.operator_note))
    return row


def add_reader(conn, body):
    return conn.execute("INSERT INTO readers VALUES(%s,%s,%s,%s) RETURNING code,specialties,capacity",
                        (body.code,body.organisation,body.specialties,body.capacity)).fetchone()


def manuscript(conn,code,*,lock=False):
    sql = "SELECT * FROM manuscripts WHERE code=%s"
    row = conn.execute(sql + (" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Anonymous manuscript not found")
    return row


def reader(conn,code,*,lock=False):
    sql = "SELECT * FROM readers WHERE code=%s"
    row = conn.execute(sql + (" FOR UPDATE" if lock else ""),(code,)).fetchone()
    if row is None:
        raise DomainError(404,"Editorial reader not found")
    return row


def exclude(conn,manuscript_code,reader_code):
    manuscript(conn,manuscript_code,lock=True)
    seen = conn.execute("SELECT 1 FROM invitations WHERE manuscript=%s AND reader=%s AND stage='scheduled'",
                        (manuscript_code,reader_code)).fetchone()
    if seen:
        raise DomainError(409,"Scheduled involvement requires editorial review outside this intake")
    return conn.execute("INSERT INTO exclusions VALUES(%s,%s) RETURNING *",(manuscript_code,reader_code)).fetchone()
