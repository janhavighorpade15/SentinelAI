import json

from app.zones.loader import ZoneLoader


def test_zone_loader(tmp_path) -> None:
    file_path = tmp_path / "zones.json"
    file_path.write_text(
        json.dumps(
            {
                "zones": [
                    {
                        "zone_id": "z1",
                        "zone_name": "entry",
                        "camera_id": "cam-1",
                        "polygon_points": [[0, 0], [10, 0], [10, 10], [0, 10]],
                        "zone_type": "restricted_area",
                        "enabled": True,
                        "priority": 5,
                        "metadata": {"level": "high"},
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    zones = ZoneLoader().load(file_path)
    assert len(zones) == 1
    assert zones[0].zone_id == "z1"
    assert zones[0].zone_name == "entry"
