"""Blind intake and editorial topic assessment."""
from fastapi import APIRouter, Depends
from core.access import allow
from core.db import transaction
from core.jobs import enqueue
from domain import catalog, topic_model

router=APIRouter(tags=["Anonymous submission"])


@router.post("/manuscripts",status_code=201)
def manuscript(body:catalog.Submission,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        return catalog.submit(conn,body)


@router.get("/manuscripts/{code}")
def view(code:str,_actor=Depends(allow())):
    with transaction() as conn:
        return catalog.manuscript(conn,code)


@router.post("/manuscripts/{code}/screenings",status_code=202)
def screen(code:str,_actor=Depends(allow("operator","admin"))):
    with transaction() as conn:
        catalog.manuscript(conn,code)
        return enqueue(conn,"blind_topic",{"code":code})


@router.get("/screenings/{ident}")
def read_model(ident:int,_actor=Depends(allow())):
    with transaction() as conn:
        return topic_model.get(conn,ident)
