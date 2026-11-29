"""Rendering style presets and prompt building.

Stable Diffusion only understands text, so a "style" is a short phrase that
is added to the user's prompt.
"""

STYLES = {
    "daylight": {
        "label": "Clear daylight",
        "suffix": "bright natural daylight, blue sky with soft clouds",
    },
    "golden_hour": {
        "label": "Golden hour",
        "suffix": "warm golden hour sunlight, long soft shadows",
    },
    "modern_glass": {
        "label": "Modern glass",
        "suffix": "contemporary architecture, glass facades, steel details, reflective windows",
    },
    "green_campus": {
        "label": "Green campus",
        "suffix": "lush landscaped gardens, tall green trees, manicured lawns, pedestrian pathways",
    },
    "overcast": {
        "label": "Soft overcast",
        "suffix": "soft overcast lighting, calm muted tones, realistic building materials",
    },
}

DEFAULT_SUBJECT = "modern university campus"
QUALITY_SUFFIX = "professional architectural photography, photorealistic, highly detailed"
NEGATIVE_PROMPT = (
    "sketch, drawing, cartoon, painting, lowres, blurry, text, watermark, "
    "distorted buildings, deformed, oversaturated, zebra crossing, crosswalk stripes"
)


def list_styles() -> list:
    return [{"id": key, "label": value["label"]} for key, value in STYLES.items()]


def build_prompt(user_prompt: str, style: str) -> str:
    """User text first (CLIP weighs early words most), then style, then quality words."""
    if style not in STYLES:
        raise ValueError(f"Unknown style '{style}'.")
    subject = (user_prompt or "").strip() or DEFAULT_SUBJECT
    return f"{subject}, {STYLES[style]['suffix']}, {QUALITY_SUFFIX}"
