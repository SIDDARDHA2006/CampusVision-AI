"""User-facing generation settings, with validation.

Every range here is checked so the API (Phase 6) can reject bad input
before any expensive model call happens.
"""
from dataclasses import dataclass
from typing import Optional

from ml.preprocessing.transforms import VALID_MODES

# "Quality" = number of denoising steps. More steps = slower, usually finer detail.
QUALITY_STEPS = {"draft": 15, "standard": 25, "high": 40}
MAX_PROMPT_CHARS = 300
MAX_VARIATIONS = 4


@dataclass
class GenerationParams:
    prompt: str = ""
    style: str = "daylight"
    mode: str = "scribble"            # which ControlNet / conditioning to use
    quality: str = "standard"         # draft | standard | high
    guidance_scale: float = 7.5       # how strongly the image follows the TEXT prompt
    control_strength: float = 1.2     # how strongly the image follows the SKETCH
    num_variations: int = 1
    seed: Optional[int] = None        # None = random (recorded in the result)

    def __post_init__(self):
        from ml.pipeline.styles import STYLES  # local import avoids a cycle

        self.prompt = (self.prompt or "").strip()
        if len(self.prompt) > MAX_PROMPT_CHARS:
            raise ValueError(f"Prompt is too long (max {MAX_PROMPT_CHARS} characters).")
        if self.style not in STYLES:
            raise ValueError(f"Unknown style '{self.style}'. Choose one of: {', '.join(STYLES)}.")
        if self.mode not in VALID_MODES:
            raise ValueError(f"Unknown mode '{self.mode}'. Choose one of: {', '.join(VALID_MODES)}.")
        if self.quality not in QUALITY_STEPS:
            raise ValueError(f"Unknown quality '{self.quality}'. Choose one of: {', '.join(QUALITY_STEPS)}.")
        if not 1.0 <= self.guidance_scale <= 20.0:
            raise ValueError("guidance_scale must be between 1 and 20.")
        if not 0.0 <= self.control_strength <= 2.0:
            raise ValueError("control_strength must be between 0 and 2.")
        if not 1 <= self.num_variations <= MAX_VARIATIONS:
            raise ValueError(f"num_variations must be between 1 and {MAX_VARIATIONS}.")
        if self.seed is not None and not 0 <= self.seed < 2**32:
            raise ValueError("seed must be between 0 and 4294967295.")

    @property
    def steps(self) -> int:
        return QUALITY_STEPS[self.quality]
