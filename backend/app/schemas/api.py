"""Request and response models (validated by Pydantic)."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

ID_PATTERN = r"^[0-9a-f]{32}$"


class HealthResponse(BaseModel):
    status: str
    mode: Literal["ai", "demo"]
    device: str
    model_loaded: bool
    base_model: str


class StyleOption(BaseModel):
    id: str
    label: str


class QualityOption(BaseModel):
    id: str
    steps: int


class OptionsResponse(BaseModel):
    styles: list[StyleOption]
    qualities: list[QualityOption]
    modes: list[str]
    defaults: dict
    limits: dict


class UploadResponse(BaseModel):
    upload_id: str
    filename: str
    width: int
    height: int
    preview_url: str


class GenerateRequest(BaseModel):
    upload_id: str = Field(pattern=ID_PATTERN)
    prompt: str = Field("", max_length=300)
    style: str = "daylight"
    mode: Literal["scribble", "canny"] = "scribble"
    quality: Literal["draft", "standard", "high"] = "standard"
    guidance_scale: float = Field(7.5, ge=1, le=20)
    control_strength: float = Field(1.2, ge=0, le=2)
    num_variations: int = Field(1, ge=1, le=4)
    seed: Optional[int] = Field(None, ge=0, lt=2**32)


class GeneratedImage(BaseModel):
    index: int
    seed: int
    url: str
    download_url: str


class Timings(BaseModel):
    load_seconds: float
    generation_seconds: float
    total_seconds: float


class GenerationResponse(BaseModel):
    generation_id: str
    backend: Literal["ai", "demo"]
    device: str
    notes: str
    prompt: str
    images: list[GeneratedImage]
    control_map_url: str
    timings: Timings
    params: dict


class HistoryItem(BaseModel):
    generation_id: str
    created_at: str
    backend: Literal["ai", "demo"]
    device: str
    prompt: str
    full_prompt: str
    style: str
    mode: str
    quality: str
    guidance_scale: float
    control_strength: float
    num_variations: int
    seeds: list[int]
    load_seconds: float
    generation_seconds: float
    notes: str
    upload_id: Optional[str] = None
    sketch_url: Optional[str] = None
    thumbnail_url: str
    images: list[GeneratedImage]
    control_map_url: str


class HistoryList(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[HistoryItem]
