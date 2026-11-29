"""Pick the compute device: CUDA (NVIDIA) > MPS (Apple) > CPU."""
from typing import Callable, Optional, Tuple

VALID_DEVICES = ("auto", "cuda", "mps", "cpu")


def _torch_capabilities() -> Tuple[bool, bool]:
    try:
        import torch
    except ImportError as exc:
        raise RuntimeError(
            "PyTorch is not installed. Run: pip install -r requirements.txt (or use --demo)."
        ) from exc
    return torch.cuda.is_available(), torch.backends.mps.is_available()


def resolve_device(preference: str = "auto",
                   capabilities: Optional[Callable[[], Tuple[bool, bool]]] = None) -> str:
    preference = (preference or "auto").lower()
    if preference not in VALID_DEVICES:
        raise ValueError(f"DEVICE must be one of: {', '.join(VALID_DEVICES)}.")
    if preference != "auto":
        return preference
    has_cuda, has_mps = (capabilities or _torch_capabilities)()
    if has_cuda:
        return "cuda"
    if has_mps:
        return "mps"
    return "cpu"
