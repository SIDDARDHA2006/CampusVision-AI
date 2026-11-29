"""Post-processing of generated images.

Plain image processing, not AI: Lanczos upscaling and a mild unsharp mask.
Stable Diffusion 1.5 works at ~512px, so this just makes the result easier to view.
"""
from PIL import Image, ImageFilter


def postprocess_image(image: Image.Image, long_side: int = 1024) -> Image.Image:
    image = image.convert("RGB")
    width, height = image.size
    if max(width, height) < long_side:  # never downscale
        scale = long_side / max(width, height)
        image = image.resize((round(width * scale), round(height * scale)), Image.LANCZOS)
    return image.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=3))
