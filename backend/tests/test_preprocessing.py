import io

import numpy as np
import pytest
from PIL import Image, ImageDraw

from ml.preprocessing.transforms import (
    EmptySketchError,
    preprocess_sketch,
    resize_for_model,
    to_canny,
    to_scribble,
)
from ml.preprocessing.validation import ImageValidationError, ValidationLimits, validate_image


def make_sketch(size=(800, 600), dark_background=False):
    bg, fg = ((0, 0, 0), (255, 255, 255)) if dark_background else ((255, 255, 255), (0, 0, 0))
    img = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(img)
    d.rectangle((100, 150, 400, 400), outline=fg, width=5)
    d.line((0, 500, size[0], 480), fill=fg, width=5)
    return img


def to_bytes(img, fmt="PNG"):
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


# ---------- validation ----------
def test_valid_png_and_jpeg_accepted():
    for fmt in ("PNG", "JPEG", "WEBP"):
        img = validate_image(to_bytes(make_sketch(), fmt))
        assert img.mode == "RGB" and img.size == (800, 600)


def test_empty_file_rejected():
    with pytest.raises(ImageValidationError, match="empty"):
        validate_image(b"")


def test_non_image_rejected():
    with pytest.raises(ImageValidationError, match="not a valid image"):
        validate_image(b"this is definitely not an image")


def test_unsupported_format_rejected():
    with pytest.raises(ImageValidationError, match="Unsupported format"):
        validate_image(to_bytes(make_sketch(), "GIF"))


def test_oversized_file_rejected():
    limits = ValidationLimits(max_bytes=100)
    with pytest.raises(ImageValidationError, match="too large"):
        validate_image(to_bytes(make_sketch()), limits)


def test_too_small_and_too_large_dimensions_rejected():
    with pytest.raises(ImageValidationError, match="too small"):
        validate_image(to_bytes(make_sketch((64, 64))))
    with pytest.raises(ImageValidationError, match="too large"):
        validate_image(to_bytes(make_sketch((900, 600))), ValidationLimits(max_side=800))


def test_truncated_file_rejected():
    data = to_bytes(make_sketch())
    with pytest.raises(ImageValidationError):
        validate_image(data[: len(data) // 2])


def test_transparent_png_becomes_white_background():
    rgba = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    ImageDraw.Draw(rgba).line((10, 10, 290, 290), fill=(0, 0, 0, 255), width=5)
    out = validate_image(to_bytes(rgba))
    assert out.mode == "RGB"
    assert out.getpixel((290, 10)) == (255, 255, 255)  # transparent -> white


# ---------- preprocessing ----------
def test_resize_keeps_aspect_and_multiple_of_8():
    out = resize_for_model(make_sketch((900, 600)), target=512)
    assert max(out.size) == 512
    assert out.size[0] % 8 == 0 and out.size[1] % 8 == 0
    assert abs(out.size[0] / out.size[1] - 1.5) < 0.05


@pytest.mark.parametrize("fn", [to_scribble, to_canny])
def test_control_map_is_white_lines_on_black(fn):
    arr = np.array(fn(make_sketch()))
    assert arr.shape[2] == 3
    assert arr.mean() < 60                 # mostly black
    assert (arr[:, :, 0] > 200).any()      # some white line pixels


def test_scribble_handles_dark_background_sketch():
    arr = np.array(to_scribble(make_sketch(dark_background=True)))
    assert arr.mean() < 60 and (arr[:, :, 0] > 200).any()


@pytest.mark.parametrize("mode", ["scribble", "canny"])
def test_preprocess_sketch_end_to_end(mode):
    result = preprocess_sketch(make_sketch(), mode=mode)
    assert result.mode == mode
    assert result.resized.size == result.control_image.size == result.size
    assert result.size[0] % 8 == 0 and result.size[1] % 8 == 0


def test_unknown_mode_rejected():
    with pytest.raises(ValueError, match="Unknown mode"):
        preprocess_sketch(make_sketch(), mode="magic")


def test_blank_sketch_rejected():
    blank = Image.new("RGB", (600, 600), "white")
    with pytest.raises(EmptySketchError):
        preprocess_sketch(blank)
