import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_tenant_data_isolation(client: AsyncClient):
    # 1. Register Tenant Alpha
    res_a = await client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": "Tenant Alpha Inc",
            "tenant_slug": "alpha-corp",
            "email": "lead@alpha.com",
            "password": "AlphaPassword123!",
            "full_name": "Alpha Lead",
        },
    )
    assert res_a.status_code == 201
    data_a = res_a.json()["data"]
    token_a = data_a["access_token"]
    tenant_a_id = data_a["tenant"]["id"]

    # 2. Register Tenant Beta
    res_b = await client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": "Tenant Beta LLC",
            "tenant_slug": "beta-corp",
            "email": "lead@beta.com",
            "password": "BetaPassword123!",
            "full_name": "Beta Lead",
        },
    )
    assert res_b.status_code == 201
    data_b = res_b.json()["data"]
    token_b = data_b["access_token"]
    tenant_b_id = data_b["tenant"]["id"]

    assert tenant_a_id != tenant_b_id

    # 3. Check current tenant context for Token A
    current_a = await client.get(
        "/api/v1/tenants/current",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert current_a.status_code == 200
    assert current_a.json()["data"]["id"] == tenant_a_id
    assert current_a.json()["data"]["slug"] == "alpha-corp"

    # 4. Check current tenant context for Token B
    current_b = await client.get(
        "/api/v1/tenants/current",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert current_b.status_code == 200
    assert current_b.json()["data"]["id"] == tenant_b_id
    assert current_b.json()["data"]["slug"] == "beta-corp"

    # 5. Verify Department Isolation
    # Departments returned for Tenant A must all have tenant_id == tenant_a_id
    depts_a = await client.get(
        "/api/v1/departments",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert depts_a.status_code == 200
    depts_a_list = depts_a.json()["data"]
    assert len(depts_a_list) == 9  # Standard 9 business departments
    for d in depts_a_list:
        assert d["tenant_id"] == tenant_a_id
        assert d["tenant_id"] != tenant_b_id

    # Departments returned for Tenant B must all have tenant_id == tenant_b_id
    depts_b = await client.get(
        "/api/v1/departments",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert depts_b.status_code == 200
    depts_b_list = depts_b.json()["data"]
    assert len(depts_b_list) == 9
    for d in depts_b_list:
        assert d["tenant_id"] == tenant_b_id
        assert d["tenant_id"] != tenant_a_id
