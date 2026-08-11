from fastapi import APIRouter
from app.api import endpoints, system

api_router = APIRouter()
api_router.include_router(endpoints.router, prefix="/images", tags=["images"])
# Note: system router is traditionally mounted at the root or under a /system scope.
# For API versioning, we will include system checks inside the /api/v1/system space or at the API root.
api_router.include_router(system.router, prefix="/system", tags=["system"])
