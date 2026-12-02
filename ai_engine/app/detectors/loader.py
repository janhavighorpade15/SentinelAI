from __future__ import annotations

import importlib
from pathlib import Path
from threading import Lock
from typing import Any

from app.logging.logger import get_logger

logger = get_logger("detectors.loader")


class ModelLoadError(RuntimeError):
    pass


class ModelLoader:
    _cache: dict[tuple[str, str], Any] = {}
    _lock = Lock()

    def __init__(self, model_path: str, device: str = "auto") -> None:
        self.model_path = model_path
        self.device = device
        self._model = None

    @staticmethod
    def resolve_device(requested_device: str) -> str:
        if requested_device and requested_device.lower() != "auto":
            return requested_device

        try:
            torch = importlib.import_module("torch")
            if hasattr(torch, "cuda") and torch.cuda.is_available():
                return "cuda:0"
        except Exception:  # noqa: BLE001
            pass
        return "cpu"

    def load(self) -> Any:
        resolved_device = self.resolve_device(self.device)
        cache_key = (self.model_path, resolved_device)
        if self._model is not None:
            return self._model

        model_path = Path(self.model_path)
        fallback_weight_name = ""
        if model_path.suffix == ".pt" and model_path.name.lower().startswith("yolo"):
            fallback_weight_name = model_path.name
        use_named_weights = not model_path.exists() and bool(fallback_weight_name)
        if not model_path.exists() and not use_named_weights:
            raise FileNotFoundError(f"YOLO model file not found: {model_path}")

        with self._lock:
            cached = self._cache.get(cache_key)
            if cached is not None:
                self._model = cached
                return cached

            try:
                ultralytics = importlib.import_module("ultralytics")
                model_ref = fallback_weight_name if use_named_weights else str(model_path)
                model = ultralytics.YOLO(model_ref)
            except Exception as exc:  # noqa: BLE001
                raise ModelLoadError(f"Unable to load YOLO model from {model_path}: {exc}") from exc

            self._cache[cache_key] = model
            self._model = model
            logger.info("model_loaded", extra={"model_path": str(model_path), "device": resolved_device})
            return model
