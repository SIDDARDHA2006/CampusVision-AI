from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool

from app.api.deps import get_service
from app.schemas.api import GenerateRequest, GeneratedImage, GenerationResponse, Timings
from ml.pipeline.params import GenerationParams

router = APIRouter()


@router.post("/generate", response_model=GenerationResponse)
async def generate(request: GenerateRequest, service=Depends(get_service)):
    try:
        params = GenerationParams(**request.model_dump(exclude={"upload_id"}))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    generation_id, result = await run_in_threadpool(service.generate, request.upload_id, params)
    base = f"/api/generations/{generation_id}"
    return GenerationResponse(
        generation_id=generation_id, backend=result.backend, device=result.device,
        notes=result.notes, prompt=result.prompt,
        images=[GeneratedImage(index=i, seed=seed, url=f"{base}/images/{i}",
                               download_url=f"{base}/images/{i}?download=true")
                for i, seed in enumerate(result.seeds, 1)],
        control_map_url=f"{base}/control",
        timings=Timings(load_seconds=round(result.load_seconds, 2),
                        generation_seconds=round(result.generation_seconds, 2),
                        total_seconds=round(result.elapsed_seconds, 2)),
        params=asdict(result.params),
    )
