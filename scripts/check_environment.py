"""Phase 3 check: verifies Python, libraries and the compute device.

Run from the project root:  python scripts/check_environment.py
It does NOT download any model. It only reports what is installed.
"""
import importlib
import platform
import sys

REQUIRED = [
    ("torch", "PyTorch"),
    ("diffusers", "Hugging Face Diffusers"),
    ("transformers", "Transformers"),
    ("accelerate", "Accelerate"),
    ("cv2", "OpenCV"),
    ("PIL", "Pillow"),
    ("numpy", "NumPy"),
    ("fastapi", "FastAPI"),
    ("uvicorn", "Uvicorn"),
    ("pydantic_settings", "pydantic-settings"),
    ("pytest", "pytest"),
]


def main() -> int:
    problems = 0
    print(f"Python  : {sys.version.split()[0]} ({platform.platform()})")
    if sys.version_info < (3, 10):
        print("  [WARN] Python 3.10+ recommended (3.11 is a safe choice).")
        problems += 1

    print("\nLibraries:")
    for module, label in REQUIRED:
        try:
            mod = importlib.import_module(module)
            print(f"  [OK]   {label:<24} {getattr(mod, '__version__', '')}")
        except ImportError:
            print(f"  [MISS] {label:<24} not installed")
            problems += 1

    print("\nCompute device:")
    try:
        import torch

        if torch.cuda.is_available():
            print(f"  [OK]   CUDA GPU: {torch.cuda.get_device_name(0)}")
        elif torch.backends.mps.is_available():
            print("  [OK]   Apple MPS (Metal) available - will be used on this Mac")
        else:
            print("  [WARN] No GPU backend found - generation would run on CPU (very slow)."
                  " Use Google Colab or Demo Mode.")
    except ImportError:
        print("  [SKIP] PyTorch missing, cannot check device")

    print("\nResult:", "all good" if problems == 0 else f"{problems} problem(s) found")
    return 0 if problems == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
