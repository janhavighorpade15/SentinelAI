from __future__ import annotations

from app.zones.models import Zone


class ZoneValidator:
    def validate(self, zone: Zone) -> None:
        if not zone.zone_id:
            raise ValueError("zone_id is required")
        if not zone.zone_name:
            raise ValueError("zone_name is required")
        if not zone.camera_id:
            raise ValueError("camera_id is required")
        if zone.polygon_points and len(zone.polygon_points) < 3:
            raise ValueError("polygon must contain at least 3 points")
