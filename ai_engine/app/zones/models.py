from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field
from pydantic import ConfigDict


class ZoneType(StrEnum):
    RESTRICTED_AREA = "restricted_area"
    WARNING_AREA = "warning_area"
    SAFE_AREA = "safe_area"
    DOOR_AREA = "door_area"
    CUSTOM = "custom"


class Zone(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    zone_id: str
    zone_name: str = Field(alias="name")
    camera_id: str
    polygon_points: list[tuple[float, float]] = Field(default_factory=list, alias="polygon")
    zone_type: ZoneType = ZoneType.CUSTOM
    enabled: bool = True
    priority: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.zone_name

    @property
    def polygon(self) -> list[tuple[float, float]]:
        return self.polygon_points
