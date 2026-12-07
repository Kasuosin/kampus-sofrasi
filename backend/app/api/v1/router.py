from fastapi import APIRouter

from app.api.v1 import admin, auth, health, staff, student

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(student.router)
api_router.include_router(staff.router)
api_router.include_router(admin.router)
