def test_register_and_reregister_updates_agent(client, auth_headers, register_payload):
    first = client.post("/api/v1/register", headers=auth_headers, json=register_payload)
    assert first.status_code == 201
    assert first.json()["status"] == "registered"

    updated = dict(register_payload)
    updated["payload"] = {"hostname": "TEST-PC-2", "os": "Windows 11", "username": "test-user"}
    second = client.post("/api/v1/register", headers=auth_headers, json=updated)
    assert second.status_code == 201

    agents = client.get("/api/v1/agents", headers=auth_headers).json()["agents"]
    assert len(agents) == 1
    assert agents[0]["hostname"] == "TEST-PC-2"

    events = client.get("/api/v1/events/victim-001", headers=auth_headers).json()["events"]
    assert [event["event_type"] for event in events] == ["REGISTER", "REGISTER"]


def test_register_rejects_invalid_agent_id(client, auth_headers, register_payload):
    register_payload["agent_id"] = "victim 001"
    response = client.post("/api/v1/register", headers=auth_headers, json=register_payload)
    assert response.status_code == 422
