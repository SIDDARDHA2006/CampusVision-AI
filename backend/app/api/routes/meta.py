from fastapi import APIRouter, Depends

from app.api.deps import get_app_settings, get_service
from app.schemas.api import HealthResponse, OptionsResponse
from ml.pipeline.params import MAX_VARIATIONS, QUALITY_STEPS
from ml.pipeline.styles import list_styles
from ml.preprocessing.transforms import VALID_MODES

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(service=Depends(get_service)):
    return HealthResponse(status="ok", mode=service.mode, device=service.device,
                          model_loaded=service.model_loaded, base_model=service.base_model)


@router.get("/options", response_model=OptionsResponse)
def options(settings=Depends(get_app_settings)):
    return OptionsResponse(
        styles=list_styles(),
        qualities=[{"id": k, "steps": v} for k, v in QUALITY_STEPS.items()],
        modes=list(VALID_MODES),
        defaults={"style": "daylight", "mode": "scribble", "quality": "standard",
                  "guidance_scale": 7.5, "control_strength": 1.2, "num_variations": 1},
        limits={"max_upload_mb": settings.MAX_UPLOAD_MB, "max_variations": MAX_VARIATIONS,
                "max_prompt_chars": 300, "formats": ["PNG", "JPEG", "WEBP"]},
    )
