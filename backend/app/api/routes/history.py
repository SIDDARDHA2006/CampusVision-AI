from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import get_history, get_service
from app.schemas.api import GeneratedImage, HistoryItem, HistoryList
from app.services.storage import ID_RE, NotFoundError

router = APIRouter()


def _to_item(row: dict) -> HistoryItem:
    base = f"/api/generations/{row['id']}"
    images = [
        GeneratedImage(index=i, seed=seed, url=f"{base}/images/{i}",
                       download_url=f"{base}/images/{i}?download=true")
        for i, seed in enumerate(row["seeds"], 1)
    ]
    upload_id = row["upload_id"]
    return HistoryItem(
        generation_id=row["id"], created_at=row["created_at"], backend=row["backend"],
        device=row["device"], prompt=row["prompt"], full_prompt=row["full_prompt"],
        style=row["style"], mode=row["mode"], quality=row["quality"],
        guidance_scale=row["guidance_scale"], control_strength=row["control_strength"],
        num_variations=row["num_variations"], seeds=row["seeds"],
        load_seconds=row["load_seconds"], generation_seconds=row["generation_seconds"],
        notes=row["notes"], upload_id=upload_id,
        sketch_url=f"/api/uploads/{upload_id}/image" if upload_id else None,
        thumbnail_url=f"{base}/images/1", images=images, control_map_url=f"{base}/control",
    )


def _valid_id(value: str) -> str:
    if not ID_RE.match(value):
        raise NotFoundError("History entry not found.")
    return value


@router.get("/history", response_model=HistoryList)
def list_history(limit: int = Query(12, ge=1, le=50), offset: int = Query(0, ge=0),
                 q: str = Query("", max_length=100), history=Depends(get_history)):
    total, rows = history.list(limit, offset, q)
    return HistoryList(total=total, limit=limit, offset=offset, items=[_to_item(r) for r in rows])


@router.get("/history/{generation_id}", response_model=HistoryItem)
def get_history_item(generation_id: str, history=Depends(get_history)):
    row = history.get(_valid_id(generation_id))
    if row is None:
        raise NotFoundError("History entry not found.")
    return _to_item(row)


@router.delete("/history/{generation_id}", status_code=204)
def delete_history_item(generation_id: str, history=Depends(get_history), service=Depends(get_service)):
    result = history.delete(_valid_id(generation_id))
    if result is None:
        raise NotFoundError("History entry not found.")
    service.storage.delete_generation(generation_id)
    # Keep the sketch while another history entry still uses it.
    if result["upload_id"] and not result["upload_in_use"]:
        service.storage.delete_upload(result["upload_id"])
    return Response(status_code=204)
