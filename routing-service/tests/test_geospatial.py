from app.schemas import PoliceCheckpoint
from app.services.geospatial import analyse_route_deviation, match_checkpoints_to_route


def test_matches_only_checkpoints_on_route_corridor_and_orders_them():
    # A simple eastbound line; coordinates are [longitude, latitude].
    route = [[80.6400, 16.5000], [80.6500, 16.5000], [80.6600, 16.5000]]
    checkpoints = [
        PoliceCheckpoint(id="later", longitude=80.6550, latitude=16.5000, on_duty=True, assigned=True),
        PoliceCheckpoint(id="off-route", longitude=80.6550, latitude=16.5100, on_duty=True, assigned=True),
        PoliceCheckpoint(id="off-duty", longitude=80.6450, latitude=16.5000, on_duty=False, assigned=True),
        PoliceCheckpoint(id="earlier", longitude=80.6450, latitude=16.5000, on_duty=True, assigned=True),
    ]
    result = match_checkpoints_to_route(route, checkpoints, corridor_width_meters=100)
    assert [item["checkpoint_id"] for item in result] == ["earlier", "later"]
    assert result[0]["distance_along_route_meters"] < result[1]["distance_along_route_meters"]


def test_excludes_unassigned_checkpoints():
    route = [[80.64, 16.50], [80.65, 16.50]]
    checkpoint = PoliceCheckpoint(
        id="not-assigned", longitude=80.645, latitude=16.5,
        on_duty=True, assigned=False,
    )
    assert match_checkpoints_to_route(route, [checkpoint], 100) == []


def test_route_deviation_detects_off_route_position():
    route = [[80.6400, 16.5000], [80.6500, 16.5000], [80.6600, 16.5000]]
    on_route = analyse_route_deviation(route, 80.6500, 16.5001, threshold_meters=100)
    off_route = analyse_route_deviation(route, 80.6500, 16.5100, threshold_meters=100)
    assert on_route["off_route"] is False
    assert off_route["off_route"] is True
    assert off_route["distance_to_route_meters"] > 100
