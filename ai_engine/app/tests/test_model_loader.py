from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from app.detectors.loader import ModelLoader


class _FakeYOLO:
    init_calls = 0

    def __init__(self, model_path: str) -> None:
        type(self).init_calls += 1
        self.model_path = model_path


def test_model_loader_caches_model(monkeypatch, tmp_path: Path) -> None:
    model_file = tmp_path / "yolo.pt"
    model_file.write_bytes(b"fake")

    monkeypatch.setattr("importlib.import_module", lambda name: SimpleNamespace(YOLO=_FakeYOLO))

    loader = ModelLoader(model_path=str(model_file), device="cpu")
    m1 = loader.load()
    m2 = loader.load()

    assert m1 is m2
    assert _FakeYOLO.init_calls == 1


def test_model_loader_missing_model_raises(tmp_path: Path) -> None:
    loader = ModelLoader(model_path=str(tmp_path / "missing.pt"), device="cpu")
    with pytest.raises(FileNotFoundError):
        loader.load()


def test_model_loader_accepts_named_weights_when_file_missing(monkeypatch) -> None:
    _FakeYOLO.init_calls = 0
    monkeypatch.setattr("importlib.import_module", lambda name: SimpleNamespace(YOLO=_FakeYOLO))

    loader = ModelLoader(model_path="yolov8n.pt", device="cpu")
    model = loader.load()

    assert model.model_path == "yolov8n.pt"
    assert _FakeYOLO.init_calls == 1


def test_model_loader_falls_back_to_basename_for_missing_nested_path(monkeypatch) -> None:
    _FakeYOLO.init_calls = 0
    monkeypatch.setattr("importlib.import_module", lambda name: SimpleNamespace(YOLO=_FakeYOLO))

    loader = ModelLoader(model_path="app/weights/yolov8n.pt", device="cpu")
    model = loader.load()

    assert model.model_path == "yolov8n.pt"
    assert _FakeYOLO.init_calls == 1
