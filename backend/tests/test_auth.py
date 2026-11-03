import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_tenant_and_login_flow(client: AsyncClient):
    # 1. Register Tenant A
    reg_payload = {
        "tenant_name": "Nexus Dynamics",
        "tenant_slug": "nexus",
        "email": "admin@nexus.ai",
        "password": "StrongPassword99!",
        "full_name": "Alex Mercer",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201
    reg_json = reg_res.json()
    assert reg_json["success"] is True
    assert "access_token" in reg_json["data"]
    assert reg_json["data"]["tenant"]["slug"] == "nexus"
    assert reg_json["data"]["user"]["role"] == "SUPER_ADMIN"

    token = reg_json["data"]["access_token"]
    refresh_token = reg_json["data"]["refresh_token"]

    # 2. Duplicate slug registration should fail
    dup_res = await client.post("/api/v1/auth/register", json=reg_payload)
    assert dup_res.status_code == 400

    # 3. Test /auth/me with Bearer token
    me_res = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    me_data = me_res.json()["data"]
    assert me_data["user"]["email"] == "admin@nexus.ai"
    assert me_data["tenant"]["name"] == "Nexus Dynamics"

    # 4. Login with valid credentials
    login_payload = {
        "email": "admin@nexus.ai",
        "password": "StrongPassword99!",
        "tenant_slug": "nexus",
    }
    login_res = await client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200
    assert "access_token" in login_res.json()["data"]

    # 5. Login with invalid password fails
    bad_login = {
        "email": "admin@nexus.ai",
        "password": "WrongPassword123!",
        "tenant_slug": "nexus",
    }
    bad_res = await client.post("/api/v1/auth/login", json=bad_login)
    assert bad_res.status_code == 401

    # 6. Refresh token flow
    refresh_res = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_res.status_code == 200
    assert "access_token" in refresh_res.json()["data"]
