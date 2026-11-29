"""Generate a render from a sketch (command line).

Examples (run from the project root):
  python scripts/generate.py sample_sketches/sample_campus_sketch.png --demo
  python scripts/generate.py sample_sketches/sample_campus_sketch.png \
      --prompt "modern university campus with glass buildings" --style modern_glass --seed 42
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))

from app.core.config import get_settings  # noqa: E402
from ml.pipeline.generator import build_renderer  # noqa: E402
from ml.pipeline.params import QUALITY_STEPS, GenerationParams  # noqa: E402
from ml.pipeline.styles import STYLES  # noqa: E402
from ml.preprocessing.transforms import VALID_MODES, preprocess_sketch  # noqa: E402
from ml.preprocessing.validation import ImageValidationError, validate_image  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser(description="CampusVision AI - sketch to render")
    p.add_argument("sketch")
    p.add_argument("--prompt", default="")
    p.add_argument("--style", default="daylight", choices=list(STYLES))
    p.add_argument("--mode", default="scribble", choices=list(VALID_MODES))
    p.add_argument("--quality", default="standard", choices=list(QUALITY_STEPS))
    p.add_argument("--guidance", type=float, default=7.5)
    p.add_argument("--control-strength", type=float, default=1.2)
    p.add_argument("--variations", type=int, default=1)
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--demo", action="store_true", help="no AI; labelled placeholder output")
    p.add_argument("--out", default=None, help="output folder (default: OUTPUT_DIR from .env)")
    a = p.parse_args()

    s = get_settings()
    out_dir = Path(a.out) if a.out else s.output_path
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        image = validate_image(Path(a.sketch).read_bytes())
        sketch = preprocess_sketch(image, a.mode)
        params = GenerationParams(
            prompt=a.prompt, style=a.style, mode=a.mode, quality=a.quality,
            guidance_scale=a.guidance, control_strength=a.control_strength,
            num_variations=a.variations, seed=a.seed,
        )
        demo = a.demo or s.DEMO_MODE
        renderer = build_renderer(
            s.BASE_MODEL_ID,
            {"scribble": s.CONTROLNET_SCRIBBLE_ID, "canny": s.CONTROLNET_CANNY_ID},
            s.DEVICE, demo,
        )
        print(f"Backend: {renderer.backend.upper()} | device: {renderer.device}")
        if renderer.backend == "ai":
            print("First run downloads the model weights (several GB). Please wait...")
        result = renderer.generate(sketch, params)
    except (ImageValidationError, ValueError, RuntimeError, OSError) as exc:  # includes ModelLoadError, GenerationError
        print(f"ERROR: {exc}")
        return 1

    stamp = time.strftime("%Y%m%d_%H%M%S")
    for i, img in enumerate(result.images, 1):
        path = out_dir / f"render_{stamp}_v{i}.png"
        img.save(path)
        print(f"Saved {path}  (seed {result.seeds[i - 1]})")
    control_path = out_dir / f"render_{stamp}_control.png"
    sketch.control_image.save(control_path)
    meta_path = out_dir / f"render_{stamp}.json"
    meta_path.write_text(json.dumps(result.to_metadata(), indent=2))
    print(f"Control map: {control_path}\nMetadata:    {meta_path}")
    print(f"Model load: {result.load_seconds:.1f}s | generation: {result.generation_seconds:.1f}s "
          f"for {len(result.images)} image(s)")
    print(result.notes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
