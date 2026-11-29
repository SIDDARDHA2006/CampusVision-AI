"""File storage for uploads and generated images.

IDs are random 32-character hex strings and are strictly validated, so a
client can never use an ID to reach files outside the storage folders.
"""
import json
import re
import shutil
import uuid
from pathlib import Path

from PIL import Image

ID_RE = re.compile(r"^[0-9a-f]{32}$")


class NotFoundError(LookupError):
    """The requested upload or generation does not exist."""


def _check_id(value: str) -> str:
    if not isinstance(value, str) or not ID_RE.match(value):
        raise NotFoundError("Item not found.")
    return value


class Storage:
    def __init__(self, upload_dir: Path, output_dir: Path):
        self.upload_dir = Path(upload_dir)
        self.output_dir = Path(output_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    # ---- uploads ----
    def save_upload(self, image: Image.Image) -> str:
        upload_id = uuid.uuid4().hex
        image.save(self.upload_dir / f"{upload_id}.png")  # re-encoded: strips metadata
        return upload_id

    def upload_path(self, upload_id: str) -> Path:
        path = self.upload_dir / f"{_check_id(upload_id)}.png"
        if not path.is_file():
            raise NotFoundError("Upload not found. Please upload the sketch again.")
        return path

    def load_upload(self, upload_id: str) -> Image.Image:
        with Image.open(self.upload_path(upload_id)) as img:
            return img.convert("RGB")

    # ---- generations ----
    def save_generation(self, result, sketch) -> str:
        generation_id = uuid.uuid4().hex
        folder = self.output_dir / generation_id
        folder.mkdir(parents=True)
        for i, image in enumerate(result.images, 1):
            image.save(folder / f"v{i}.png")
        sketch.control_image.save(folder / "control.png")
        (folder / "metadata.json").write_text(json.dumps(result.to_metadata(), indent=2))
        return generation_id

    def _generation_file(self, generation_id: str, name: str) -> Path:
        path = self.output_dir / _check_id(generation_id) / name
        if not path.is_file():
            raise NotFoundError("Generated image not found.")
        return path

    def image_path(self, generation_id: str, index: int) -> Path:
        return self._generation_file(generation_id, f"v{int(index)}.png")

    def control_path(self, generation_id: str) -> Path:
        return self._generation_file(generation_id, "control.png")

    def load_metadata(self, generation_id: str) -> dict:
        return json.loads(self._generation_file(generation_id, "metadata.json").read_text())

    # ---- deleting (used by the history page) ----
    def delete_generation(self, generation_id: str) -> None:
        folder = self.output_dir / _check_id(generation_id)
        if folder.is_dir():
            shutil.rmtree(folder)

    def delete_upload(self, upload_id: str) -> None:
        (self.upload_dir / f"{_check_id(upload_id)}.png").unlink(missing_ok=True)
