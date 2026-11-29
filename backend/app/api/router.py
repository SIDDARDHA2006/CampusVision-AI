from fastapi import APIRouter

from app.api.routes import files, generate, history, meta, upload

api_router = APIRouter(prefix="/api")
for module in (meta, upload, generate, files, history):
    api_router.include_router(module.router)
