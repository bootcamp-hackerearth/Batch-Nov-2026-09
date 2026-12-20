# Allowed frontend origin
def test_cors_allows_configured_origin(client):
    response = client.options(
        "/api/v1/members/test-member",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET"
        }
    )

    assert response.headers.get("Access-Control-Allow-Origin") == "http://localhost:3000"
    assert "GET" in response.headers.get("Access-Control-Allow-Methods", "")


# Disallowed origin
def test_cors_blocks_unconfigured_origin(client):
    response = client.options(
        "/api/v1/members/test-member",
        headers={
            "Origin": "http://malicious-site.com",
            "Access-Control-Request-Method": "GET"
        }
    )

    assert response.headers.get("Access-Control-Allow-Origin") is None