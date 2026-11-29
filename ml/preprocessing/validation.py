"""Image validation: decide whether an uploaded file is a usable sketch.

Checks (in order): not empty, size limit, real image, allowed format,
dimension limits. Returns a clean RGB Pillow image or raises
ImageValidationError with a human-readable message.
"""
import io
from dataclasses import dataclass

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ImageValidationError(ValueError):
    """Raised when an uploaded image cannot be used."""


@dataclass(frozen=True)
class ValidationLimits:
    max_bytes: int = 10 * 1024 * 1024
    min_side: int = 128
    max_side: int = 4096


def validate_image(data: bytes, limits: ValidationLimits = ValidationLimits()) -> Image.Image:
    if not data:
        raise ImageValidationError("The uploaded file is empty.")
    if len(data) > limits.max_bytes:
        mb = limits.max_bytes / (1024 * 1024)
        raise ImageValidationError(f"File is too large. Maximum size is {mb:.0f} MB.")

    try:
        image = Image.open(io.BytesIO(data))
        fmt = image.format
        width, height = image.size  # read from header, image not decoded yet
    except Image.DecompressionBombError as exc:
        raise ImageValidationError("Image has too many pixels to process safely.") from exc
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError("The file is not a valid image.") from exc

    if fmt not in ALLOWED_FORMATS:
        allowed = ", ".join(sorted(ALLOWED_FORMATS))
        raise ImageValidationError(f"Unsupported format '{fmt}'. Allowed formats: {allowed}.")
    if min(width, height) < limits.min_side:
        raise ImageValidationError(
            f"Image is too small ({width}x{height}). Shortest side must be at least {limits.min_side}px."
        )
    if max(width, height) > limits.max_side:
        raise ImageValidationError(
            f"Image is too large ({width}x{height}). Longest side must be at most {limits.max_side}px."
        )

    try:
        image.load()  # fully decode; catches truncated or corrupt files
    except (OSError, ValueError) as exc:
        raise ImageValidationError("The image file is corrupted or incomplete.") from exc

    image = ImageOps.exif_transpose(image)  # respect phone-camera rotation
    return _to_rgb_on_white(image)


def _to_rgb_on_white(image: Image.Image) -> Image.Image:
    """Convert to RGB. Transparent areas become white (like paper)."""
    if image.mode in ("RGBA", "LA") or (image.mode == "P" and "transparency" in image.info):
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        return Image.alpha_composite(background, rgba).convert("RGB")
    return image.convert("RGB")
