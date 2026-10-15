from fastapi import APIRouter
from app.api.repositories import router as repositories_router
from app.api.features import router as features_router

api_router = APIRouter(prefix="/api")
api_router.include_router(repositories_router)
api_router.include_router(features_router)
