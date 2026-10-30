def register(client, headers, payload):
    response = client.post("/api/v1/register", headers=headers, json=payload)
    assert response.status_code == 201


def create_command(client, headers, command_type="GET_HOST_INFO"):
    return client.post(
        "/api/v1/commands",
        headers=headers,
        json={
            "agent_id": "victim-001",
            "slot_date": "2023-07-30",
            "command_type": command_type,
            "payload": {},
            "encoding": "plain-json",
        },
    )


def test_full_register_command_result_flow(client, auth_headers, register_payload):
    register(client, auth_headers, register_payload)
    created = create_command(client, auth_headers)
    assert created.status_code == 201
    command_id = created.json()["command_id"]
    assert created.json()["status"] == "pending"

    polled = client.get("/api/v1/commands/victim-001/next", headers=auth_headers)
    assert polled.status_code == 200
    command = polled.json()["command"]
    assert command["command_id"] == command_id
    assert command["status"] == "delivered"

    no_more = client.get("/api/v1/commands/victim-001/next", headers=auth_headers)
    assert no_more.json() == {"command": None}

    result_payload = {
        "agent_id": "victim-001",
        "command_id": command_id,
        "success": True,
        "payload": {"hostname": "TEST-PC", "os": "Windows 11"},
        "encoding": "plain-json",
    }
    result = client.post("/api/v1/results", headers=auth_headers, json=result_payload)
    assert result.status_code == 201
    assert result.json()["status"] == "completed"
    assert result.json()["duplicate"] is False

    duplicate = client.post("/api/v1/results", headers=auth_headers, json=result_payload)
    assert duplicate.status_code == 201
    assert duplicate.json()["duplicate"] is True

    events = client.get("/api/v1/events/victim-001", headers=auth_headers).json()["events"]
    assert [event["event_type"] for event in events] == ["REGISTER", "COMMAND", "RESULT"]
    command_event = next(event for event in events if event["event_type"] == "COMMAND")
    assert command_event["status"] == "completed"

    results = client.get("/api/v1/results/victim-001", headers=auth_headers).json()["results"]
    assert len(results) == 1
    assert results[0]["command_id"] == command_id


def test_command_validation(client, auth_headers, register_payload):
    missing_agent = create_command(client, auth_headers)
    assert missing_agent.status_code == 404

    register(client, auth_headers, register_payload)
    forbidden = create_command(client, auth_headers, "RUN_POWERSHELL")
    assert forbidden.status_code == 400


def test_result_requires_delivered_command(client, auth_headers, register_payload):
    register(client, auth_headers, register_payload)
    command_id = create_command(client, auth_headers).json()["command_id"]
    response = client.post(
        "/api/v1/results",
        headers=auth_headers,
        json={
            "agent_id": "victim-001",
            "command_id": command_id,
            "success": False,
            "payload": {"error": "not delivered"},
            "encoding": "plain-json",
        },
    )
    assert response.status_code == 409


def test_failed_result_changes_command_status(client, auth_headers, register_payload):
    register(client, auth_headers, register_payload)
    command_id = create_command(client, auth_headers, "GET_CURRENT_USER").json()["command_id"]
    client.get("/api/v1/commands/victim-001/next", headers=auth_headers)
    response = client.post(
        "/api/v1/results",
        headers=auth_headers,
        json={
            "agent_id": "victim-001",
            "command_id": command_id,
            "success": False,
            "payload": {"error": "simulated failure"},
            "encoding": "plain-json",
        },
    )
    assert response.status_code == 201
    assert response.json()["status"] == "failed"


def test_oldest_pending_command_is_returned_first(client, auth_headers, register_payload):
    register(client, auth_headers, register_payload)
    first = create_command(client, auth_headers, "GET_HOST_INFO").json()["command_id"]
    second = create_command(client, auth_headers, "GET_CURRENT_TIME").json()["command_id"]

    first_polled = client.get("/api/v1/commands/victim-001/next", headers=auth_headers).json()["command"]
    second_polled = client.get("/api/v1/commands/victim-001/next", headers=auth_headers).json()["command"]
    assert first_polled["command_id"] == first
    assert second_polled["command_id"] == second
