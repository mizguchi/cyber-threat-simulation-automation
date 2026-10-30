from fastapi.testclient import TestClient

from app import create_app


def test_database_persists_across_app_restart(settings, auth_headers, register_payload):
    first_app = create_app(settings)
    with TestClient(first_app) as first_client:
        response = first_client.post(
            "/api/v1/register",
            headers=auth_headers,
            json=register_payload,
        )
        assert response.status_code == 201

    second_app = create_app(settings)
    with TestClient(second_app) as second_client:
        response = second_client.get("/api/v1/agents", headers=auth_headers)
        assert response.status_code == 200
        agents = response.json()["agents"]
        assert len(agents) == 1
        assert agents[0]["agent_id"] == "victim-001"
