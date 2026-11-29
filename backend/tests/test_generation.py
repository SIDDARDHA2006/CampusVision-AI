import pytest
from PIL import Image, ImageDraw

from ml.pipeline.device import resolve_device
from ml.pipeline.generator import (
    CampusRenderer, DemoRenderer, GenerationError, ModelLoadError, build_renderer,
)
from ml.pipeline.params import GenerationParams
from ml.pipeline.postprocess import postprocess_image
from ml.pipeline.styles import DEFAULT_SUBJECT, STYLES, build_prompt, list_styles
from ml.preprocessing.transforms import preprocess_sketch


@pytest.fixture
def sketch():
    img = Image.new("RGB", (800, 600), "white")
    d = ImageDraw.Draw(img)
    d.rectangle((100, 150, 400, 400), outline="black", width=5)
    d.line((0, 500, 800, 480), fill="black", width=5)
    return preprocess_sketch(img)


class FakePipe:
    """Stands in for the diffusion pipeline so tests need no model weights."""
    def __init__(self):
        self.calls = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        class Out:
            images = [Image.new("RGB", (512, 344), (10, 120, 200))]
        return Out()


@pytest.fixture(autouse=True)
def plain_generator(monkeypatch):
    monkeypatch.setattr(CampusRenderer, "_make_generator", staticmethod(lambda seed: seed))


# ---------- params ----------
def test_default_params_valid():
    p = GenerationParams()
    assert p.steps == 25 and p.num_variations == 1


@pytest.mark.parametrize("kwargs", [
    {"style": "nope"}, {"mode": "nope"}, {"quality": "nope"}, {"guidance_scale": 0},
    {"guidance_scale": 25}, {"control_strength": 3}, {"num_variations": 0},
    {"num_variations": 5}, {"seed": -1}, {"prompt": "x" * 301},
])
def test_invalid_params_rejected(kwargs):
    with pytest.raises(ValueError):
        GenerationParams(**kwargs)


# ---------- prompts / styles / device ----------
def test_build_prompt_uses_user_text_and_style():
    out = build_prompt("campus with a library", "golden_hour")
    assert out.startswith("campus with a library")
    assert STYLES["golden_hour"]["suffix"] in out


def test_build_prompt_default_subject_and_unknown_style():
    assert build_prompt("  ", "daylight").startswith(DEFAULT_SUBJECT)
    with pytest.raises(ValueError):
        build_prompt("x", "nope")
    assert len(list_styles()) == len(STYLES)


def test_resolve_device():
    assert resolve_device("cpu") == "cpu"
    assert resolve_device("auto", lambda: (True, True)) == "cuda"
    assert resolve_device("auto", lambda: (False, True)) == "mps"
    assert resolve_device("auto", lambda: (False, False)) == "cpu"
    with pytest.raises(ValueError):
        resolve_device("tpu")


# ---------- postprocess ----------
def test_postprocess_upscales_but_never_downscales():
    out = postprocess_image(Image.new("RGB", (512, 344)))
    assert max(out.size) == 1024 and abs(out.size[0] / out.size[1] - 512 / 344) < 0.01
    big = postprocess_image(Image.new("RGB", (2000, 1000)))
    assert big.size == (2000, 1000)


# ---------- demo renderer ----------
def test_demo_renderer_is_labelled_and_varies(sketch):
    result = DemoRenderer().generate(sketch, GenerationParams(num_variations=2, seed=5))
    assert result.backend == "demo" and "no AI" in result.notes
    assert len(result.images) == 2 and result.seeds == [5, 6]
    assert max(result.images[0].size) == 1024
    import numpy as np
    assert not np.array_equal(np.array(result.images[0]), np.array(result.images[1]))


# ---------- AI renderer with a fake pipeline ----------
def test_campus_renderer_passes_correct_arguments(sketch):
    fake, loads = FakePipe(), []
    renderer = CampusRenderer("base", {"scribble": "cn-s", "canny": "cn-c"}, "cpu",
                              loader=lambda mode: loads.append(mode) or fake)
    params = GenerationParams(prompt="glass campus", quality="draft", guidance_scale=9,
                              control_strength=0.8, num_variations=3, seed=100)
    result = renderer.generate(sketch, params)

    assert result.backend == "ai" and len(result.images) == 3
    assert result.seeds == [100, 101, 102]
    assert [c["generator"] for c in fake.calls] == [100, 101, 102]
    call = fake.calls[0]
    assert call["image"] is sketch.control_image
    assert call["num_inference_steps"] == 15 and call["guidance_scale"] == 9
    assert call["controlnet_conditioning_scale"] == 0.8
    assert call["prompt"].startswith("glass campus")
    assert loads == ["scribble"]  # loaded once, reused for all variations


def test_campus_renderer_reloads_on_mode_change(sketch):
    loads = []
    renderer = CampusRenderer("b", {"scribble": "s", "canny": "c"}, "cpu",
                              loader=lambda mode: loads.append(mode) or FakePipe())
    renderer.generate(sketch, GenerationParams(mode="scribble"))
    renderer.generate(sketch, GenerationParams(mode="scribble"))
    renderer.generate(sketch, GenerationParams(mode="canny"))
    assert loads == ["scribble", "canny"]


def test_model_load_failure_raises_helpful_error(sketch):
    def broken(mode):
        raise OSError("no internet")
    renderer = CampusRenderer("b", {"scribble": "s"}, "cpu", loader=broken)
    with pytest.raises(ModelLoadError, match="DEMO_MODE"):
        renderer.generate(sketch, GenerationParams())


def test_generation_failure_is_wrapped(sketch):
    class Boom:
        def __call__(self, **kw):
            raise RuntimeError("out of memory")
    renderer = CampusRenderer("b", {"scribble": "s"}, "cpu", loader=lambda m: Boom())
    with pytest.raises(GenerationError, match="out of memory"):
        renderer.generate(sketch, GenerationParams())


def test_metadata_is_json_safe(sketch):
    import json
    result = DemoRenderer().generate(sketch, GenerationParams(seed=1))
    json.dumps(result.to_metadata())


def test_build_renderer_demo_flag():
    assert isinstance(build_renderer("b", {}, "cpu", demo=True), DemoRenderer)
    assert isinstance(build_renderer("b", {}, "cpu", demo=False), CampusRenderer)
