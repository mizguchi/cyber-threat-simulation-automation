def test_health_reports_database(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_operator_page_loads(client):
    response = client.get("/operator")
    assert response.status_code == 200
    assert "Calendar C2 이벤트 현황" in response.text
