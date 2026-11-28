from fastapi import APIRouter

from app.api.v1 import auth, contracts, lookups

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(contracts.router)
api_router.include_router(lookups.router)
