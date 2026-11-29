"""Glue between the API and the ML pipeline.

Runs one generation at a time (a laptop GPU cannot safely run several
Stable Diffusion jobs together) and loads the model lazily on first use.
"""
import logging
import threading
from typing import Callable, Optional

from app.services.history import HistoryStore
from app.services.storage import Storage
from ml.pipeline.generator import BaseRenderer
from ml.pipeline.params import GenerationParams
from ml.preprocessing.transforms import preprocess_sketch


log = logging.getLogger(__name__)


class BusyError(RuntimeError):
    """Another generation is already running."""


class GenerationService:
    def __init__(self, storage: Storage, renderer_factory: Callable[[], BaseRenderer],
                 demo: bool, device_pref: str, base_model: str, target_size: int = 512,
                 history: Optional[HistoryStore] = None):
        self.storage = storage
        self._factory = renderer_factory
        self._demo = demo
        self._device_pref = device_pref
        self.base_model = base_model
        self.target_size = target_size
        self.history = history
        self._renderer = None
        self._init_lock = threading.Lock()
        self._busy = threading.Lock()

    @property
    def mode(self) -> str:
        return self._renderer.backend if self._renderer else ("demo" if self._demo else "ai")

    @property
    def device(self) -> str:
        return self._renderer.device if self._renderer else self._device_pref

    @property
    def model_loaded(self) -> bool:
        return bool(self._renderer and getattr(self._renderer, "_pipe", True) is not None
                    and self._renderer.backend == "ai" and getattr(self._renderer, "_pipe", None))

    def _get_renderer(self) -> BaseRenderer:
        with self._init_lock:
            if self._renderer is None:
                self._renderer = self._factory()
            return self._renderer

    def generate(self, upload_id: str, params: GenerationParams):
        if not self._busy.acquire(blocking=False):
            raise BusyError("A generation is already running. Please wait a moment and try again.")
        try:
            image = self.storage.load_upload(upload_id)
            sketch = preprocess_sketch(image, params.mode, self.target_size)
            result = self._get_renderer().generate(sketch, params)
            generation_id = self.storage.save_generation(result, sketch)
            if self.history is not None:
                try:
                    self.history.add(generation_id, upload_id, result.to_metadata())
                except Exception:  # a history problem must never lose a finished render
                    log.exception("Could not record generation %s in history", generation_id)
            return generation_id, result
        finally:
            self._busy.release()
