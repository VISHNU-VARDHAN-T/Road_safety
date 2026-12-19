from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get('/health')
    assert response.status_code == 200
    assert response.json()['status'] == 'ok'


def test_route_plan_uses_route_geometry_and_returns_checkpoint_matches(monkeypatch):
    async def fake_route(*args, **kwargs):
        return {
            'distance_meters': 2500,
            'duration_seconds': 420,
            'geometry': {
                'type': 'LineString',
                'coordinates': [[80.6400, 16.5000], [80.6500, 16.5000], [80.6600, 16.5000]],
            },
            'steps': [],
            'source': 'OSRM / OpenStreetMap road network',
            'traffic_aware': False,
        }

    monkeypatch.setattr('app.main.calculate_osrm_route', fake_route)
    response = client.post('/api/v1/routes/plan', json={
        'origin': {'longitude': 80.6400, 'latitude': 16.5000},
        'destination': {'longitude': 80.6600, 'latitude': 16.5000},
        'corridor_width_meters': 100,
        'checkpoints': [
            {'id': 'TP-1', 'longitude': 80.645, 'latitude': 16.500, 'on_duty': True, 'assigned': True},
            {'id': 'TP-2', 'longitude': 80.655, 'latitude': 16.510, 'on_duty': True, 'assigned': True},
        ],
    })
    assert response.status_code == 200
    body = response.json()
    assert body['route']['estimated_duration_seconds'] == 420
    assert body['police']['matched_count'] == 1
    assert body['police']['checkpoints'][0]['checkpoint_id'] == 'TP-1'


def test_route_deviation_endpoint_reports_off_route_position():
    response = client.post('/api/v1/routes/check-deviation', json={
        'current_position': {'longitude': 80.6500, 'latitude': 16.5100},
        'route_coordinates': [[80.6400, 16.5000], [80.6500, 16.5000], [80.6600, 16.5000]],
        'threshold_meters': 100,
    })
    assert response.status_code == 200, response.text
    body = response.json()
    assert body['off_route'] is True
    assert body['distance_to_route_meters'] > 100
