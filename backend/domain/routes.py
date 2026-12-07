"""Expose blind intake and independent editorial approval."""
from fastapi import APIRouter
from domain import reader_routes, recommend_routes, submission_routes

router=APIRouter()
router.include_router(submission_routes.router)
router.include_router(reader_routes.router)
router.include_router(recommend_routes.router)
