"""FastAPI application factory.

Run from the project root:
  python -m uvicorn app.main:create_app --factory --app-dir backend --reload
Interactive API docs: http://127.0.0.1:8000/docs
"""
import logging
from typing import Callable, Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import Settings, get_settings
from app.services.generation_service import BusyError, GenerationService
from app.services.history import HistoryStore
from app.services.storage import NotFoundError, Storage
from ml.pipeline.generator import GenerationError, ModelLoadError, build_renderer
from ml.preprocessing.transforms import EmptySketchError
from ml.preprocessing.validation import ImageValidationError


def _handler(status: int):
    async def handle(request: Request, exc: Exception):
        return JSONResponse(status_code=status, content={"detail": str(exc)})
    return handle


def create_app(settings: Optional[Settings] = None,
               renderer_factory: Optional[Callable] = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title=settings.APP_NAME, version="0.1.0",
                  description="Sketch-to-photoreal campus renderer API")

    storage = Storage(settings.upload_path, settings.output_path)
    factory = renderer_factory or (lambda: build_renderer(
        settings.BASE_MODEL_ID,
        {"scribble": settings.CONTROLNET_SCRIBBLE_ID, "canny": settings.CONTROLNET_CANNY_ID},
        settings.DEVICE, settings.DEMO_MODE))
    history = HistoryStore(settings.output_path / "history.db")
    try:
        history.backfill(settings.output_path)  # pick up renders made before history existed
    except Exception:
        logging.getLogger(__name__).warning("History backfill failed", exc_info=True)
    app.state.settings = settings
    app.state.history = history
    app.state.service = GenerationService(
        storage, factory, demo=settings.DEMO_MODE, device_pref=settings.DEVICE,
        base_model=settings.BASE_MODEL_ID, history=history)

    origins = {settings.FRONTEND_ORIGIN, "http://127.0.0.1:5173", "http://localhost:5173"}
    app.add_middleware(CORSMiddleware, allow_origins=sorted(origins),
                       allow_methods=["*"], allow_headers=["*"])

    # Most specific exception types first.
    for exc_type, status in ((EmptySketchError, 422), (ImageValidationError, 400),
                             (NotFoundError, 404), (BusyError, 429),
                             (ModelLoadError, 503), (GenerationError, 500)):
        app.add_exception_handler(exc_type, _handler(status))

    app.include_router(api_router)
    return app
