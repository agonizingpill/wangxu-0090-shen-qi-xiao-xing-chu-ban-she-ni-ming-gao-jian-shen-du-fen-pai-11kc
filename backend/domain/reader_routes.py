"""Editorial reader slots, exclusion, and confirmed anonymous dockets."""
from fastapi import APIRouter, Depends
from core.access import allow
from core.db import transaction
from domain import catalog, invitations, schedule

router=APIRouter(tags=["Blind editorial schedule"])


@router.post("/readers",status_code=201)
def register(body:catalog.Reader,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return catalog.add_reader(conn,body)


@router.post("/manuscripts/{code}/exclusions/{reader}",status_code=201)
def exclude(code:str,reader:str,_actor=Depends(allow("admin"))):
    with transaction() as conn:
        return catalog.exclude(conn,code,reader)


@router.post("/manuscripts/{code}/invitations",status_code=201)
def invite(code:str,body:invitations.Offer,actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return invitations.open_offer(conn,code,body,actor["username"])


@router.get("/invitations/{ident}")
def invitation(ident:int,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return invitations.get(conn,ident)


@router.post("/invitations/{ident}/reply")
def response(ident:int,body:invitations.Response,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return invitations.reply(conn,ident,body)


@router.post("/invitations/{ident}/schedule",status_code=201)
def sign(ident:int,body:schedule.Docket,actor=Depends(allow("admin"))):
    with transaction() as conn:
        return schedule.sign(conn,ident,body,actor["username"])


@router.post("/invitations/{ident}/withdraw")
def withdraw(ident:int, body:invitations.Withdrawal,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return invitations.withdraw(conn,ident,body)


@router.get("/schedules/{code}")
def detail(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return schedule.get(conn,code)
