"""Central configuration. All settings come from environment variables / .env."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    APP_NAME: str = "CampusVision AI"
    DEBUG: bool = True

    BASE_MODEL_ID: str = "stable-diffusion-v1-5/stable-diffusion-v1-5"
    CONTROLNET_SCRIBBLE_ID: str = "lllyasviel/control_v11p_sd15_scribble"
    CONTROLNET_CANNY_ID: str = "lllyasviel/control_v11p_sd15_canny"

    DEVICE: str = "auto"
    DEMO_MODE: bool = False

    MAX_UPLOAD_MB: int = 10
    MIN_IMAGE_SIZE: int = 128
    MAX_IMAGE_SIZE: int = 4096

    UPLOAD_DIR: str = "outputs/uploads"
    OUTPUT_DIR: str = "outputs/generated"
    FRONTEND_ORIGIN: str = "http://localhost:5173"

    @property
    def upload_path(self) -> Path:
        return PROJECT_ROOT / self.UPLOAD_DIR

    @property
    def output_path(self) -> Path:
        return PROJECT_ROOT / self.OUTPUT_DIR


@lru_cache
def get_settings() -> Settings:
    return Settings()
