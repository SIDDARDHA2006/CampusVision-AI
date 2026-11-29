from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.api.deps import get_app_settings, get_service
from app.schemas.api import UploadResponse
from ml.preprocessing.validation import ValidationLimits, validate_image

router = APIRouter()


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload_sketch(file: UploadFile = File(...), service=Depends(get_service),
                        settings=Depends(get_app_settings)):
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    data = await file.read(max_bytes + 1)  # read one byte past the limit to detect oversize
    limits = ValidationLimits(max_bytes=max_bytes, min_side=settings.MIN_IMAGE_SIZE,
                              max_side=settings.MAX_IMAGE_SIZE)
    image = await run_in_threadpool(validate_image, data, limits)
    upload_id = await run_in_threadpool(service.storage.save_upload, image)
    return UploadResponse(upload_id=upload_id, filename=file.filename or "sketch",
                          width=image.width, height=image.height,
                          preview_url=f"/api/uploads/{upload_id}/image")
