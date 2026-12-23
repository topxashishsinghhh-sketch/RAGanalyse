"""API router - health plus all endpoint groups."""
from fastapi import APIRouter

from app.api.endpoints import auth, college_structure, notices, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(college_structure.router)
api_router.include_router(notices.router)


@api_router.get("/health")
def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "PolicyTime"}
