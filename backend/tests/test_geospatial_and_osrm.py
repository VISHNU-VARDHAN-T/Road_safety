from unittest.mock import patch

from app.models.domain import PoliceCheckpoint, PoliceOfficer
from app.services.geospatial import match_checkpoints_along_route
from app.services.osrm import calculate_route


def _make_cp(cp_id: str, lat: float, lon: float, on_duty: bool = True) -> PoliceCheckpoint:
    cp = PoliceCheckpoint(
        id=cp_id,
        name=f"Checkpoint {cp_id}",
        corridor_area="Test Corridor",
        latitude=lat,
        longitude=lon,
        on_duty=on_duty,
        is_demo_data=True,
    )
    cp.officers = [
        PoliceOfficer(
            id=f"OFF-{cp_id}",
            name=f"Officer {cp_id}",
            badge_number=cp_id,
            phone="Demo",
            on_duty=on_duty,
            checkpoint_id=cp_id,
            is_demo_data=True,
        )
    ]
    return cp


def test_shapely_checkpoint_matching_orders_and_filters_by_metric_corridor():
    # Route heading roughly NW -> SE along MG Road in Vijayawada (~3 km)
    route_coords = [
        [16.5190, 80.6380],
        [16.5122, 80.6432],
        [16.5062, 80.6480],
    ]
    cp_first = _make_cp("CP-1", 16.5150, 80.6410, on_duty=True)
    cp_second = _make_cp("CP-2", 16.5085, 80.6462, on_duty=True)
    cp_far = _make_cp("CP-FAR", 16.5500, 80.7000, on_duty=True)  # ~7 km away
    cp_off_duty = _make_cp("CP-OFF", 16.5122, 80.6432, on_duty=False)

    matched = match_checkpoints_along_route(
        route_coords_lat_lon=route_coords,
        total_duration_seconds=360.0,
        checkpoints=[cp_second, cp_far, cp_off_duty, cp_first],
        corridor_radius_meters=400.0,
    )

    assert [m.checkpoint.id for m in matched] == ["CP-1", "CP-2"]
    assert [m.route_order for m in matched] == [1, 2]
    assert matched[0].eta_minutes < matched[1].eta_minutes
    assert matched[0].distance_to_route_meters < 400.0


def test_osrm_success_and_fallback_behavior():
    fake_osrm_json = {
        "code": "Ok",
        "routes": [
            {
                "distance": 2410.5,
                "duration": 310.0,
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[80.6380, 16.5190], [80.6432, 16.5122], [80.6480, 16.5062]],
                },
            }
        ],
    }

    class FakeResp:
        def raise_for_status(self):
            return None

        def json(self):
            return fake_osrm_json

    with patch("app.services.osrm.httpx.Client.get", return_value=FakeResp()) as mock_get:
        res = calculate_route(16.5190, 80.6380, 16.5062, 80.6480, allow_network=True)
        assert res.routing_source == "OSRM"
        assert res.distance_meters == 2410.5
        # Verify coordinates converted from [lon, lat] to [lat, lon]
        assert res.coordinates[0] == [16.519, 80.638]
        # Verify lon,lat order in OSRM URL
        called_url = mock_get.call_args[0][0]
        assert "80.638000,16.519000;80.648000,16.506200" in called_url

    # Fallback when network fails
    with patch("app.services.osrm.httpx.Client.get", side_effect=RuntimeError("offline")):
        fallback = calculate_route(16.5190, 80.6380, 16.5062, 80.6480, allow_network=True)
        assert fallback.routing_source == "FALLBACK_ESTIMATE"
        assert fallback.fallback_reason is not None
        assert len(fallback.coordinates) >= 2
