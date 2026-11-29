"""The generation pipeline.

CampusRenderer : real AI generation (pretrained Stable Diffusion 1.5 + ControlNet).
DemoRenderer   : NO AI. Draws a clearly labelled placeholder so the app can be
                 demonstrated without model weights or a GPU.
Both share the same interface so the backend does not care which one it uses.
"""
import random
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, List, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from ml.pipeline.device import resolve_device
from ml.pipeline.params import GenerationParams
from ml.pipeline.postprocess import postprocess_image
from ml.pipeline.styles import NEGATIVE_PROMPT, build_prompt
from ml.preprocessing.transforms import PreprocessResult

AI_NOTE = ("Generated with pretrained Stable Diffusion 1.5 + ControlNet. "
           "The models were not trained or fine-tuned by this project.")
DEMO_NOTE = "DEMO MODE: no AI model was run. This image is a placeholder, not a real render."


class ModelLoadError(RuntimeError):
    """The model weights could not be loaded or downloaded."""


class GenerationError(RuntimeError):
    """The model failed while generating an image."""


@dataclass
class GenerationResult:
    images: List[Image.Image]
    seeds: List[int]
    prompt: str
    negative_prompt: str
    params: GenerationParams
    backend: str                 # "ai" or "demo"
    device: str
    elapsed_seconds: float
    notes: str
    model_info: dict = field(default_factory=dict)
    load_seconds: float = 0.0    # one-time model loading (0 if already loaded)

    @property
    def generation_seconds(self) -> float:
        return max(0.0, self.elapsed_seconds - self.load_seconds)

    def to_metadata(self) -> dict:
        """JSON-safe description of the run (no images)."""
        return {
            "backend": self.backend, "device": self.device, "notes": self.notes,
            "prompt": self.prompt, "negative_prompt": self.negative_prompt,
            "seeds": self.seeds, "elapsed_seconds": round(self.elapsed_seconds, 2),
            "load_seconds": round(self.load_seconds, 2),
            "generation_seconds": round(self.generation_seconds, 2),
            "params": asdict(self.params), "model_info": self.model_info,
        }


class BaseRenderer:
    backend = "base"
    device = "none"
    notes = ""
    _load_seconds = 0.0

    def _render_one(self, sketch: PreprocessResult, prompt: str, negative: str,
                    params: GenerationParams, seed: int) -> Image.Image:
        raise NotImplementedError

    def _decorate(self, image: Image.Image) -> Image.Image:
        return image

    def model_info(self) -> dict:
        return {}

    def generate(self, sketch: PreprocessResult, params: GenerationParams) -> GenerationResult:
        self._load_seconds = 0.0
        base_seed = params.seed if params.seed is not None else random.randrange(2**32 - 8)
        seeds = [base_seed + i for i in range(params.num_variations)]
        prompt = build_prompt(params.prompt, params.style)
        start = time.perf_counter()
        images = []
        for seed in seeds:
            raw = self._render_one(sketch, prompt, NEGATIVE_PROMPT, params, seed)
            images.append(self._decorate(postprocess_image(raw)))
        return GenerationResult(
            images=images, seeds=seeds, prompt=prompt, negative_prompt=NEGATIVE_PROMPT,
            params=params, backend=self.backend, device=self.device,
            elapsed_seconds=time.perf_counter() - start, notes=self.notes,
            model_info=self.model_info(), load_seconds=self._load_seconds,
        )


class CampusRenderer(BaseRenderer):
    backend = "ai"
    notes = AI_NOTE

    def __init__(self, base_model_id: str, controlnet_ids: dict, device: str = "auto",
                 loader: Optional[Callable[[str], Callable]] = None):
        self.base_model_id = base_model_id
        self.controlnet_ids = controlnet_ids
        self.device = resolve_device(device)
        self._loader = loader          # injectable, so tests need no model weights
        self._pipe = None
        self._mode = None

    def model_info(self) -> dict:
        return {"base_model": self.base_model_id, "controlnet": self.controlnet_ids.get(self._mode)}

    # ---- loading (heavy imports happen only here) ----
    def _load_controlnet(self, mode: str):
        import torch
        from diffusers import ControlNetModel

        dtype = torch.float16 if self.device == "cuda" else torch.float32
        return ControlNetModel.from_pretrained(self.controlnet_ids[mode], torch_dtype=dtype).to(self.device)

    def _load_default(self, mode: str):
        import torch
        from diffusers import StableDiffusionControlNetPipeline, UniPCMultistepScheduler

        dtype = torch.float16 if self.device == "cuda" else torch.float32
        pipe = StableDiffusionControlNetPipeline.from_pretrained(
            self.base_model_id, controlnet=self._load_controlnet(mode), torch_dtype=dtype,
            safety_checker=None, requires_safety_checker=False,
        )
        pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config)
        pipe.to(self.device)
        if self.device in ("mps", "cpu"):
            pipe.enable_attention_slicing()  # lowers memory use
        return pipe

    def _ensure_pipeline(self, mode: str):
        if self._pipe is not None and self._mode == mode:
            return self._pipe
        t0 = time.perf_counter()
        try:
            if self._pipe is None or self._loader is not None:
                self._pipe = (self._loader or self._load_default)(mode)
            else:  # same Stable Diffusion weights, just swap the ControlNet
                self._pipe.controlnet = self._load_controlnet(mode)
        except Exception as exc:
            self._pipe = None
            raise ModelLoadError(
                f"Could not load the model ({exc}). Check your internet connection, free disk "
                "space (~6 GB) and the model IDs in .env, or use DEMO_MODE=true."
            ) from exc
        self._mode = mode
        self._load_seconds += time.perf_counter() - t0
        return self._pipe

    @staticmethod
    def _make_generator(seed: int):
        import torch

        return torch.Generator(device="cpu").manual_seed(seed)  # CPU generator = reproducible on MPS too

    # ---- generation ----
    def _render_one(self, sketch, prompt, negative, params, seed):
        pipe = self._ensure_pipeline(params.mode)
        try:
            output = pipe(
                prompt=prompt, negative_prompt=negative, image=sketch.control_image,
                num_inference_steps=params.steps, guidance_scale=params.guidance_scale,
                controlnet_conditioning_scale=params.control_strength,
                generator=self._make_generator(seed),
            )
            return output.images[0]
        except Exception as exc:
            raise GenerationError(f"Image generation failed: {exc}") from exc


class DemoRenderer(BaseRenderer):
    backend = "demo"
    notes = DEMO_NOTE

    def _render_one(self, sketch, prompt, negative, params, seed):
        rng = random.Random(seed)
        width, height = sketch.size
        sky = np.array([rng.randint(110, 170), rng.randint(160, 200), 235], dtype=float)
        ground = np.array([rng.randint(70, 110), rng.randint(130, 160), rng.randint(70, 100)], dtype=float)
        t = np.linspace(0, 1, height)[:, None, None]
        background = (sky * (1 - t) + ground * t) * np.ones((1, width, 1))
        lines = (np.array(sketch.control_image)[:, :, :1] > 0).astype(float)
        canvas = background * (1 - lines) + 255 * lines
        return Image.fromarray(canvas.astype("uint8"))

    def _decorate(self, image):
        image = image.copy()
        draw = ImageDraw.Draw(image, "RGBA")
        font = ImageFont.load_default(size=max(14, image.width // 30))
        draw.rectangle((0, 0, image.width, image.height // 12), fill=(150, 0, 0, 220))
        draw.text((12, 6), "DEMO MODE - NOT AI GENERATED", fill="white", font=font)
        return image


def build_renderer(base_model_id: str, controlnet_ids: dict, device: str = "auto",
                   demo: bool = False) -> BaseRenderer:
    if demo:
        return DemoRenderer()
    return CampusRenderer(base_model_id, controlnet_ids, device)
