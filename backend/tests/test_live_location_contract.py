from datetime import datetime, timedelta, timezone

from tests.conftest import login_as
from app.database import get_session_factory
from app.models.domain import RouteRecord


def test_member4_contract_active_assignment_and_location(client):
    ambulance = login_as(client, "amb21")
    active = client.get("/api/v1/ambulances/AP-108-021/assignments/active", headers=ambulance)
    assert active.status_code == 200, active.text
    assert active.json()["assignmentId"] == "DSP-2026-0001"
    assert active.json()["status"] == "EN_ROUTE_TO_SCENE"

    location = client.post(
        "/api/v1/ambulances/AP-108-021/location",
        json={
            "latitude": 16.5189, "longitude": 80.6382,
            "accuracy_meters": 12, "source": "simulated-gps",
        },
        headers=ambulance,
    )
    assert location.status_code == 200, location.text
    assert location.json()["ambulance"]["latitude"] == 16.5189


def test_off_route_location_triggers_reroute_after_cooldown(client):
    ambulance = login_as(client, "amb21")
    factory = get_session_factory()
    with factory() as db:
        route = db.query(RouteRecord).filter(
            RouteRecord.dispatch_id == "DSP-2026-0001", RouteRecord.is_active.is_(True)
        ).first()
        route.created_at = datetime.now(timezone.utc) - timedelta(minutes=2)
        db.commit()

    response = client.post(
        "/api/v1/ambulances/AP-108-021/location",
        json={
            "latitude": 16.5300, "longitude": 80.7000,
            "accuracy_meters": 10, "source": "simulated-gps",
        },
        headers=ambulance,
    )
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["deviation"]["off_route"] is True
    assert payload["rerouted"] is True


def test_police_contract_alerts_and_unable_to_clear(client):
    officer = login_as(client, "police_naidu")
    alerts = client.get("/api/v1/police/OFF-042/alerts", headers=officer)
    assert alerts.status_code == 200, alerts.text
    rows = alerts.json()["alerts"]
    assert rows
    changed = client.patch(
        f"/api/v1/police/alerts/{rows[0]['id']}/status",
        json={"status": "UNABLE_TO_CLEAR"},
        headers=officer,
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["status"] == "Unable to clear"
