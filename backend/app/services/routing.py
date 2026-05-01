"""RoutingService — distance/time between two addresses, plus optimal stop ordering.

Architected so a future Google Route Optimization API adapter can swap in
without touching callers.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol


@dataclass
class Stop:
    walk_id: int
    address: str
    apt: str | None = None
    lat: float | None = None
    lon: float | None = None


@dataclass
class TravelLeg:
    from_walk_id: int
    to_walk_id: int
    minutes: float
    meters: float


class RoutingAdapter(Protocol):
    def travel_time_minutes(self, origin: str, dest: str) -> float: ...
    def order_stops(self, stops: list[Stop], start_address: str | None = None) -> list[Stop]: ...


# A tiny built-in geocode cache for the addresses in the seed roster — lets the
# mock adapter return realistic distances offline. Approximate lat/lon, BPC/Tribeca.
_FALLBACK_GEO: dict[str, tuple[float, float]] = {
    "400 chambers": (40.7177, -74.0140),
    "212 warren": (40.7167, -74.0125),
    "210 warren": (40.7166, -74.0124),
    "200 chambers": (40.7167, -74.0107),
    "80 chambers": (40.7146, -74.0073),
    "200 north end": (40.7151, -74.0163),
    "211 north end": (40.7158, -74.0164),
    "300 north end": (40.7176, -74.0167),
    "450 north end": (40.7196, -74.0177),
    "20 river terrace": (40.7159, -74.0173),
    "2 river terrace": (40.7142, -74.0166),
    "41 river terrace": (40.7166, -74.0177),
    "350 south end": (40.7106, -74.0162),
    "350 albany": (40.7112, -74.0157),
    "456 washington": (40.7197, -74.0107),
    "481 washington": (40.7202, -74.0114),
    "311 greenwich": (40.7176, -74.0095),
    "4 white": (40.7180, -74.0050),
    "7 dey": (40.7106, -74.0099),
    "220": (40.7160, -74.0100),
}


def _approx_geocode(addr: str) -> tuple[float, float]:
    a = (addr or "").lower()
    for key, latlon in _FALLBACK_GEO.items():
        if key in a:
            return latlon
    # default = center of BPC
    return (40.7160, -74.0140)


def _haversine_meters(a: tuple[float, float], b: tuple[float, float]) -> float:
    R = 6371000
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * R * math.asin(math.sqrt(h))


class MockRoutingAdapter:
    """Walking-time estimator using haversine + a 5 km/h walking speed."""

    WALK_M_PER_MIN = 5000 / 60  # 5 km/h ≈ 83 m/min

    def travel_time_minutes(self, origin: str, dest: str) -> float:
        if not origin or not dest:
            return 5.0
        meters = _haversine_meters(_approx_geocode(origin), _approx_geocode(dest))
        return max(2.0, meters / self.WALK_M_PER_MIN)

    def order_stops(self, stops: list[Stop], start_address: str | None = None) -> list[Stop]:
        # Greedy nearest-neighbor. Replace with Google Route Optimization for >10 stops.
        if not stops:
            return []
        remaining = list(stops)
        ordered: list[Stop] = []
        current = start_address or remaining[0].address
        while remaining:
            nxt = min(remaining, key=lambda s: self.travel_time_minutes(current, s.address))
            ordered.append(nxt)
            remaining.remove(nxt)
            current = nxt.address
        return ordered


class GoogleRoutingAdapter:
    """Real adapter wrapping Google Distance Matrix + Directions APIs.

    TODO: swap in Google Route Optimization API for >10 stops; it solves
    a proper VRP rather than greedy NN.
    """

    def __init__(self, api_key: str) -> None:
        self.api_key = api_key

    def travel_time_minutes(self, origin: str, dest: str) -> float:
        # TODO: call Google Distance Matrix API:
        #   GET https://maps.googleapis.com/maps/api/distancematrix/json
        #     ?origins=<origin>&destinations=<dest>&mode=walking&key=<api_key>
        # Parse rows[0].elements[0].duration.value (seconds). Cache per (origin,dest).
        raise NotImplementedError("GoogleRoutingAdapter.travel_time_minutes — TODO")

    def order_stops(self, stops: list[Stop], start_address: str | None = None) -> list[Stop]:
        # TODO: call Google Directions API with optimize:true waypoints:
        #   GET https://maps.googleapis.com/maps/api/directions/json
        #     ?origin=<start>&destination=<last>&waypoints=optimize:true|<addr1>|<addr2>...
        # Use returned waypoint_order to reorder `stops`.
        raise NotImplementedError("GoogleRoutingAdapter.order_stops — TODO")
