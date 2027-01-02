from __future__ import annotations

import json
from typing import Any, Iterable, Tuple

from app.schemas.region import RegionBounds, RegionResponse


def _compute_bounds(geojson: dict[str, Any]) -> RegionBounds:
    """Compute the bounding box of a GeoJSON geometry.

    Supports `Polygon` and `MultiPolygon` types. For a Polygon, all linear
    rings are considered; for a MultiPolygon, every polygon and its rings are
    considered. Raises ``ValueError`` for unsupported geometry types.
    """

    def _iter_points(geom: dict[str, Any]) -> Iterable[Tuple[float, float]]:
        geom_type = geom.get("type")
        if geom_type == "Polygon":
            # Coordinates: List[LinearRing], each LinearRing is List[Point]
            for ring in geom["coordinates"]:
                for pt in ring:
                    # Expect [lon, lat]
                    yield (pt[0], pt[1])
        elif geom_type == "MultiPolygon":
            # Coordinates: List[Polygon], each Polygon is List[LinearRing]
            for polygon in geom["coordinates"]:
                for ring in polygon:
                    for pt in ring:
                        yield (pt[0], pt[1])
        else:
            raise ValueError(f"Unsupported geometry type: {geom_type}")

    # Collect all longitudes and latitudes
    lons: list[float] = []
    lats: list[float] = []
    for lon, lat in _iter_points(geojson):
        lons.append(lon)
        lats.append(lat)

    if not lons or not lats:
        raise ValueError("Geometry contains no coordinate points")

    return RegionBounds(
        west=min(lons),
        south=min(lats),
        east=max(lons),
        north=max(lats),
    )


def get_region_info() -> RegionResponse:
    from ai.config import get_settings

    settings = get_settings()
    geojson = json.loads(settings.aoi_geojson)

    return RegionResponse(
        regionId=settings.region_name,
        aoiName=settings.aoi_name,
        geojson=geojson,
        bounds=_compute_bounds(geojson),
        satelliteCollection=settings.satellite_collection,
        predictionHorizonDays=settings.prediction_horizon_days,
    )
