def test_protected_endpoint_rejects_missing_token(client):
    response = client.get("/api/v1/agents")
    assert response.status_code == 401


def test_protected_endpoint_rejects_wrong_token(client):
    response = client.get("/api/v1/agents", headers={"Authorization": "Bearer wrong"})
    assert response.status_code == 401


def test_protected_endpoint_accepts_token(client, auth_headers):
    response = client.get("/api/v1/agents", headers=auth_headers)
    assert response.status_code == 200
