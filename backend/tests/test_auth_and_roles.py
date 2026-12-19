from tests.conftest import login_as


def test_health_and_auth_login_and_me(client):
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["database_connected"] is True

    # Unauthenticated access is rejected
    assert client.get("/api/v1/incidents").status_code == 401

    # Invalid password rejected
    bad = client.post("/api/v1/auth/login", json={"username": "dispatcher", "password": "wrong"})
    assert bad.status_code == 401

    headers = login_as(client, "dispatcher")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["role"] == "DISPATCHER"

    # Only the two police accounts advertised on the login page are active.
    for hidden_username in ("police_teja", "police_varma", "police_babu", "police_devi"):
        response = client.post(
            "/api/v1/auth/login",
            json={"username": hidden_username, "password": "ResQ@123"},
        )
        assert response.status_code == 401
    assert client.post(
        "/api/v1/auth/login",
        json={"username": "police_prasad", "password": "ResQ@123"},
    ).status_code == 200
    dispatcher_headers = login_as(client, "dispatcher")
    checkpoints = client.get("/api/v1/police/checkpoints", headers=dispatcher_headers).json()
    active_officers = {
        officer["id"]
        for checkpoint in checkpoints
        for officer in checkpoint["officers"]
    }
    assert active_officers == {"OFF-042", "OFF-018"}


def test_role_based_access_restrictions(client):
    amb_headers = login_as(client, "amb21")
    police_headers = login_as(client, "police_naidu")

    # Ambulance and Police cannot create incidents
    incident_payload = {
        "incident_type": "Road collision",
        "severity": "High",
        "priority": "Immediate",
        "location_name": "Kanaka Durga Flyover",
        "latitude": 16.516,
        "longitude": 80.618,
        "report_source": "108",
        "description": "Test",
    }
    assert client.post("/api/v1/incidents", json=incident_payload, headers=amb_headers).status_code == 403
    assert client.post("/api/v1/incidents", json=incident_payload, headers=police_headers).status_code == 403

    # Ambulance 21 cannot update Ambulance 34
    assert (
        client.patch(
            "/api/v1/ambulances/AP-108-034/status",
            json={"status": "Arrived at accident"},
            headers=amb_headers,
        ).status_code
        == 403
    )

    # A police account cannot acknowledge a notification assigned to the other account.
    dispatcher_headers = login_as(client, "dispatcher")
    all_notifs = client.get("/api/v1/police/notifications", headers=dispatcher_headers).json()
    assert all(n["officer_id"] in {"OFF-042", "OFF-018"} for n in all_notifs)
    account_for_officer = {"OFF-042": "police_naidu", "OFF-018": "police_prasad"}
    for notification in all_notifs:
        assigned_username = account_for_officer[notification["officer_id"]]
        other_username = "police_prasad" if assigned_username == "police_naidu" else "police_naidu"
        other_headers = login_as(client, other_username)
        assert client.post(
            f"/api/v1/police/notifications/{notification['id']}/acknowledge",
            headers=other_headers,
        ).status_code == 403
        break
