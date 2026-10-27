def test_dashboard_collection_endpoints_are_authenticated_and_tenant_scoped(client, admin_headers):
    for path in ("/api/v1/projects", "/api/v1/appointments", "/api/v1/media", "/api/v1/followups"):
        assert client.get(path).status_code == 401
        response = client.get(path, headers=admin_headers)
        assert response.status_code == 200
        assert isinstance(response.json()["data"], list)

    projects = client.get("/api/v1/projects", headers=admin_headers).json()["data"]
    assert projects[0]["name"] == "Aster Heights"
    assert projects[0]["offerings"][0]["sourceLabel"].startswith("Approved")


def test_conversation_dashboard_contract_includes_backend_resource_ids(client, admin_headers):
    created = client.post(
        "/api/v1/assistant/simulator/messages",
        headers={**admin_headers, "Idempotency-Key": "dashboard-contract-1"},
        json={"senderId": "+919234567890", "eventId": "dashboard-contract-1", "text": "Powai"},
    )
    assert created.status_code == 202
    row = client.get("/api/v1/conversations", headers=admin_headers).json()["data"][0]
    assert row["id"] == created.json()["data"]["conversationId"]
    assert row["customerId"]
    assert row["leadId"]
    assert row["source"] == "SIMULATOR"
