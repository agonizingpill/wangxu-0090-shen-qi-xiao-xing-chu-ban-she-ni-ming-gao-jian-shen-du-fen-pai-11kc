"""Pin an accepted inclusion using an independent editor and a blind docket."""
from pydantic import BaseModel, Field

from core.errors import DomainError
from domain import catalog, eligibility, invitations


class Docket(BaseModel):
    docket: str = Field(pattern=catalog.Code)


def sign(conn, ident, body, actor):
    invite=invitations.get(conn,ident,lock=True)
    catalog.manuscript(conn,invite["manuscript"],lock=True)
    reader=catalog.reader(conn,invite["reader"],lock=True)
    if invite["stage"]!="accepted" or invite["invited_by"]==actor:
        raise DomainError(409,"Independent editor needs an accepted invitation before scheduling")
    eligibility.require(conn,invite["manuscript"],reader,invite["screening"])
    conn.execute("UPDATE invitations SET stage='scheduled' WHERE id=%s",(ident,))
    conn.execute("INSERT INTO blind_schedules(invitation,manuscript,docket,signed_by) VALUES(%s,%s,%s,%s)",
                 (ident,invite["manuscript"],body.docket,actor))
    return get(conn,body.docket)


def get(conn,code):
    row=conn.execute(
        "SELECT s.docket,s.manuscript,m.anonymous_title,i.reader,s.signed_by,s.signed_at FROM blind_schedules s "
        "JOIN manuscripts m ON m.code=s.manuscript JOIN invitations i ON i.id=s.invitation WHERE s.docket=%s",(code,),
    ).fetchone()
    if row is None:
        raise DomainError(404,"Signed docket not found")
    return row
