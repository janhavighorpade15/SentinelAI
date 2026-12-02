from app.zones.geometry import point_in_polygon


def test_point_in_polygon_inside_outside_and_edge() -> None:
    polygon = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]

    assert point_in_polygon((5.0, 5.0), polygon) is True
    assert point_in_polygon((15.0, 5.0), polygon) is False
    assert point_in_polygon((0.0, 5.0), polygon) is True
