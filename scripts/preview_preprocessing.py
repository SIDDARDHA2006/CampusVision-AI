"""See what the model will 'see': python scripts/preview_preprocessing.py <sketch> [outdir]
Saves resized sketch + scribble map + canny map side by side."""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.preprocessing.transforms import preprocess_sketch  # noqa: E402
from ml.preprocessing.validation import validate_image  # noqa: E402

src = Path(sys.argv[1])
outdir = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("outputs/generated")
outdir.mkdir(parents=True, exist_ok=True)

image = validate_image(src.read_bytes())
scribble = preprocess_sketch(image, "scribble")
canny = preprocess_sketch(image, "canny")
w, h = scribble.size
sheet = Image.new("RGB", (w * 3, h), "white")
for i, im in enumerate((scribble.resized, scribble.control_image, canny.control_image)):
    sheet.paste(im, (i * w, 0))
out = outdir / "preprocessing_preview.png"
sheet.save(out)
print(f"Image validated. Model input size: {scribble.size}. Saved {out}")
print("Left: resized sketch | Middle: scribble map | Right: canny map")
