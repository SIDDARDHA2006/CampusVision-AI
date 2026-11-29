"""Turn a validated sketch into the control image ControlNet needs.

ControlNet (scribble / canny) expects WHITE lines on a BLACK background,
at a size that is a multiple of 8 (Stable Diffusion requirement).
"""
from dataclasses import dataclass

import cv2
import numpy as np
from PIL import Image

from ml.preprocessing.validation import ImageValidationError

VALID_MODES = ("scribble", "canny")
MIN_LINE_FRACTION = 0.001  # at least 0.1% of pixels must be line pixels


class EmptySketchError(ImageValidationError):
    """Raised when no drawn lines can be found in the sketch."""


@dataclass
class PreprocessResult:
    resized: Image.Image        # RGB sketch at model size (shown in UI)
    control_image: Image.Image  # RGB white-on-black map (fed to ControlNet)
    mode: str
    size: tuple                 # (width, height)


def resize_for_model(image: Image.Image, target: int = 512, multiple: int = 8) -> Image.Image:
    """Scale so the longest side is `target`, keeping aspect ratio.
    Both sides are rounded to a multiple of 8 (SD 1.5 works best at ~512)."""
    width, height = image.size
    scale = target / max(width, height)
    new_w = max(multiple, round(width * scale / multiple) * multiple)
    new_h = max(multiple, round(height * scale / multiple) * multiple)
    return image.resize((new_w, new_h), Image.LANCZOS)


def to_canny(image: Image.Image, low: int = 100, high: int = 200) -> Image.Image:
    """Canny edge detector: best for clean, high-contrast drawings."""
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)  # remove tiny noise first
    edges = cv2.Canny(blurred, low, high)
    return Image.fromarray(np.stack([edges] * 3, axis=-1))


def to_scribble(image: Image.Image, thickness: int = 2) -> Image.Image:
    """Scribble map: best for rough hand-drawn sketches or photos of paper.

    Adaptive thresholding copes with uneven lighting. Dark-background sketches
    (chalk-style) are flipped first so both cases are handled the same way.
    """
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    if gray.mean() < 127:       # dark background: flip so lines are dark on light
        gray = 255 - gray
    blurred = cv2.GaussianBlur(gray, (3, 3), 0)
    # Dark lines on light paper -> they become WHITE in the mask.
    mask = cv2.adaptiveThreshold(
        blurred, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 10
    )
    mask = cv2.medianBlur(mask, 3)  # drop isolated noise pixels
    if thickness > 1:
        kernel = np.ones((thickness, thickness), np.uint8)
        mask = cv2.dilate(mask, kernel, iterations=1)
    return Image.fromarray(np.stack([mask] * 3, axis=-1))


def preprocess_sketch(
    image: Image.Image,
    mode: str = "scribble",
    target_size: int = 512,
    canny_low: int = 100,
    canny_high: int = 200,
) -> PreprocessResult:
    if mode not in VALID_MODES:
        raise ValueError(f"Unknown mode '{mode}'. Choose one of: {', '.join(VALID_MODES)}.")

    resized = resize_for_model(image, target=target_size)
    control = to_canny(resized, canny_low, canny_high) if mode == "canny" else to_scribble(resized)

    line_fraction = float((np.array(control)[:, :, 0] > 0).mean())
    if line_fraction < MIN_LINE_FRACTION:
        raise EmptySketchError(
            "No lines were detected in the sketch. Use darker, thicker lines on a plain background."
        )
    return PreprocessResult(resized=resized, control_image=control, mode=mode, size=resized.size)
