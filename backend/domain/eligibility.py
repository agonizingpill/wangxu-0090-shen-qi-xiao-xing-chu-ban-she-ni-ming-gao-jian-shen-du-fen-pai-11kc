"""Enforce private conflicts alongside public subject specialization."""
from core.errors import DomainError
from domain import topic_model


def require(conn, paper, reader, fit):
    rank=topic_model.get(conn,fit)
    if rank["manuscript"]!=paper or rank["recommendations"]["ranked"][0]["topic"] not in reader["specialties"]:
        raise DomainError(409,"Top supported topic must fit this reader and manuscript")
    if rank["recommendations"]["ranked"][0]["probability"]<.58:
        raise DomainError(409,"Topic match is too uncertain to invite a specialist")
    affiliation=conn.execute("SELECT organisation FROM sealed_affiliations WHERE manuscript=%s",(paper,)).fetchone()
    listed=conn.execute("SELECT 1 FROM exclusions WHERE (manuscript,reader)=(%s,%s)",(paper,reader["code"])).fetchone()
    if affiliation["organisation"]==reader["organisation"] or listed:
        raise DomainError(409,"Editorial conflict of interest blocks this invitation")
