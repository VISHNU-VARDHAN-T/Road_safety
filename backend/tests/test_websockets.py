from tests.conftest import login_as


def test_websocket_dispatcher_receives_incident_and_police_events(client):
    dispatcher_headers = login_as(client, "dispatcher")
    token = dispatcher_headers["Authorization"].split(" ")[1]

    with client.websocket_connect(f"/api/v1/ws/dispatcher?token={token}") as ws:
        resp = client.post(
            "/api/v1/incidents",
            json={
                "incident_type": "Road collision",
                "severity": "High",
                "priority": "Immediate",
                "location_name": "MG Road Test Junction",
                "latitude": 16.5122,
                "longitude": 80.6432,
                "report_source": "108",
                "description": "WebSocket broadcast test",
            },
            headers=dispatcher_headers,
        )
        assert resp.status_code == 201
        msg = ws.receive_json()
        assert msg["event"] == "incident_created"
        assert msg["data"]["location_name"] == "MG Road Test Junction"
