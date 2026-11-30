import math
from typing import Dict, List, Tuple


class HippocampalSpatialMap:
    """Models entorhinal Grid Cells (periodic spatial coordinates) and hippocampal
    Place Cells (location-specific firing fields) for mental room/GPS mapping."""

    def __init__(self, place_radius_m: float = 15.0):
        self.place_radius_m = place_radius_m
        self.place_cells: Dict[str, Tuple[float, float]] = {}
        self.active_place: str = "origin_home"
        self.grid_phase: List[float] = [0.0, 0.0, 0.0]

    @staticmethod
    def _haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371000.0
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = math.radians(lat2 - lat1)
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * (math.sin(dl / 2.0) ** 2)
        return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))

    def update_position(self, lat: float, lon: float, label: str = "") -> Dict[str, object]:
        """Computes 3-scale hexagonal Grid Cell phases and activates or recruits a Place Cell."""
        # 1. Entorhinal Grid Cells (3 spatial frequencies at 60-degree orientations)
        x_m = lon * 111320.0 * math.cos(math.radians(lat))
        y_m = lat * 110540.0
        scales = (5.0, 15.0, 45.0)
        self.grid_phase = [
            round(0.5 * (1.0 + math.cos((x_m + y_m * 0.577) / s)), 4)
            for s in scales
        ]

        # 2. Hippocampal Place Cell lookup or recruitment
        matched_place = None
        min_dist = float("inf")
        for place_id, (plat, plon) in self.place_cells.items():
            dist = self._haversine_m(lat, lon, plat, plon)
            if dist <= self.place_radius_m and dist < min_dist:
                min_dist = dist
                matched_place = place_id

        if matched_place is None:
            matched_place = label.strip() or f"place_{len(self.place_cells) + 1}"
            self.place_cells[matched_place] = (round(lat, 6), round(lon, 6))
            min_dist = 0.0

        self.active_place = matched_place
        return {
            "active_place": matched_place,
            "total_place_cells": len(self.place_cells),
            "distance_from_center_m": round(min_dist, 2),
            "grid_cell_phases": self.grid_phase,
        }
