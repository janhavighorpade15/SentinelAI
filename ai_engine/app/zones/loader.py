from __future__ import annotations

import json
from pathlib import Path

from app.zones.models import Zone
from app.zones.validator import ZoneValidator


class ZoneLoader:
    def __init__(self, validator: ZoneValidator | None = None) -> None:
        self.validator = validator or ZoneValidator()

    def load(self, file_path: str | Path) -> list[Zone]:
        path = Path(file_path)
        if not path.exists():
            return []
        payload = json.loads(path.read_text(encoding="utf-8"))
        items = payload.get("zones", []) if isinstance(payload, dict) else payload
        zones = [Zone.model_validate(item) for item in items]
        for zone in zones:
            self.validator.validate(zone)
        return zones
