from fastapi import APIRouter, Depends, Path
from fastapi.responses import FileResponse

from app.api.deps import get_service

router = APIRouter()


@router.get("/uploads/{upload_id}/image")
def get_upload(upload_id: str, service=Depends(get_service)):
    return FileResponse(service.storage.upload_path(upload_id), media_type="image/png")


@router.get("/generations/{generation_id}")
def get_generation_metadata(generation_id: str, service=Depends(get_service)):
    return service.storage.load_metadata(generation_id)


@router.get("/generations/{generation_id}/images/{index}")
def get_generated_image(generation_id: str, index: int = Path(ge=1, le=4),
                        download: bool = False, service=Depends(get_service)):
    path = service.storage.image_path(generation_id, index)
    return FileResponse(
        path, media_type="image/png",
        filename=f"campusvision_{generation_id[:8]}_v{index}.png",
        content_disposition_type="attachment" if download else "inline",
    )


@router.get("/generations/{generation_id}/control")
def get_control_map(generation_id: str, service=Depends(get_service)):
    return FileResponse(service.storage.control_path(generation_id), media_type="image/png")
