from tests.conftest import login_as


def test_full_end_to_end_emergency_coordination_workflow(client):
    dispatcher = login_as(client, "dispatcher")
    amb16 = login_as(client, "amb16")

    # STEP 1: Dispatcher registers incident from 112 call
    create_resp = client.post(
        "/api/v1/incidents",
        json={
            "incident_type": "Multi-vehicle collision",
            "severity": "Critical",
            "priority": "Immediate",
            "location_name": "NTR Circle Flyover, Vijayawada",
            "latitude": 16.5048,
            "longitude": 80.6538,
            "report_source": "112",
            "description": "Dispatcher-entered 112 crash report",
        },
        headers=dispatcher,
    )
    assert create_resp.status_code == 201, create_resp.text
    incident = create_resp.json()
    inc_id = incident["id"]
    assert incident["status"] == "Reported"

    # STEP 2: Ambulance recommendations prioritize ALS for Critical severity
    recs_resp = client.post(f"/api/v1/incidents/{inc_id}/ambulance-recommendations", headers=dispatcher)
    assert recs_resp.status_code == 200
    recs = recs_resp.json()
    assert len(recs) >= 3
    assert recs[0]["recommended"] is True

    # Confirm assignment with ALS Unit 16 (AP-108-016)
    assign_resp = client.post(
        f"/api/v1/incidents/{inc_id}/assign-ambulance",
        json={"ambulance_id": "AP-108-016", "recommendation_reason": "Dispatcher confirmed ALS Unit 16"},
        headers=dispatcher,
    )
    assert assign_resp.status_code == 201, assign_resp.text
    dispatch = assign_resp.json()
    assert dispatch["ambulance_id"] == "AP-108-016"
    assert dispatch["active_route"]["route_phase"] == "TO_ACCIDENT"
    assert len(dispatch["police_notifications"]) >= 1

    # Dispatcher selects a recommended hospital
    hosp_recs = client.post(f"/api/v1/incidents/{inc_id}/hospital-recommendations", headers=dispatcher).json()
    assert len(hosp_recs) >= 3
    chosen_hosp = hosp_recs[0]["hospital_id"]
    hosp_assign = client.post(
        f"/api/v1/incidents/{inc_id}/assign-hospital",
        json={"hospital_id": chosen_hosp},
        headers=dispatcher,
    )
    assert hosp_assign.status_code == 200
    assert hosp_assign.json()["hospital_id"] == chosen_hosp

    # STEP 5: Police officer acknowledges and clears a notification
    notif = dispatch["police_notifications"][0]
    officer_username = {
        "OFF-042": "police_naidu",
        "OFF-018": "police_prasad",
    }.get(notif["officer_id"])
    assert officer_username is not None
    actor_headers = login_as(client, officer_username) if officer_username else dispatcher
    ack = client.post(f"/api/v1/police/notifications/{notif['id']}/acknowledge", headers=actor_headers)
    assert ack.status_code == 200
    assert ack.json()["status"] == "Acknowledged"

    clear = client.patch(
        f"/api/v1/police/notifications/{notif['id']}/status",
        json={"status": "Cleared"},
        headers=actor_headers,
    )
    assert clear.status_code == 200
    assert clear.json()["status"] == "Cleared"

    # STEP 6-8: Ambulance advances through stages -> Patient onboard triggers TO_HOSPITAL route
    for stage in ["En route to accident", "Arrived at accident"]:
        r = client.patch("/api/v1/ambulances/AP-108-016/status", json={"status": stage}, headers=amb16)
        assert r.status_code == 200

    onboard = client.patch(
        "/api/v1/ambulances/AP-108-016/status",
        json={"status": "Patient onboard"},
        headers=amb16,
    )
    assert onboard.status_code == 200
    onboard_dispatch = onboard.json()["dispatch"]
    assert onboard_dispatch["active_route"]["route_phase"] == "TO_HOSPITAL"
    assert any(n["route_phase"] == "TO_HOSPITAL" for n in onboard_dispatch["police_notifications"])

    # STEP 9: Ambulance completes hospital arrival & completion -> unit becomes Available again
    for stage in ["En route to hospital", "Arrived at hospital", "Completed"]:
        r = client.patch("/api/v1/ambulances/AP-108-016/status", json={"status": stage}, headers=amb16)
        assert r.status_code == 200

    final_inc = client.get(f"/api/v1/incidents/{inc_id}", headers=dispatcher).json()
    assert final_inc["status"] == "Completed"
    final_amb = client.get("/api/v1/ambulances/AP-108-016", headers=dispatcher).json()
    assert final_amb["status"] == "Available"

    # Metrics reflect dynamic DB counts
    metrics = client.get("/api/v1/metrics", headers=dispatcher).json()
    assert metrics["completed_incidents"] >= 2
    assert metrics["total_incidents"] >= 4
