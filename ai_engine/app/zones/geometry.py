from __future__ import annotations


def point_on_segment(point: tuple[float, float], a: tuple[float, float], b: tuple[float, float], epsilon: float = 1e-9) -> bool:
    px, py = point
    ax, ay = a
    bx, by = b

    cross = (py - ay) * (bx - ax) - (px - ax) * (by - ay)
    if abs(cross) > epsilon:
        return False

    dot = (px - ax) * (bx - ax) + (py - ay) * (by - ay)
    if dot < -epsilon:
        return False

    length_sq = (bx - ax) ** 2 + (by - ay) ** 2
    if dot - length_sq > epsilon:
        return False

    return True


def point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    if len(polygon) < 3:
        return False

    inside = False
    x, y = point
    n = len(polygon)

    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]

        if point_on_segment(point, (x1, y1), (x2, y2)):
            return True

        intersects = ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / ((y2 - y1) or 1e-12) + x1)
        if intersects:
            inside = not inside

    return inside
