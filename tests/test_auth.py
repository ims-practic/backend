"""Аутентификация и RBAC: логин, /me, разграничение прав по ролям."""

import pytest


@pytest.mark.asyncio
async def test_login_success_200(client, test_password):
    response = await client.post(
        "/api/auth/login", json={"username": "operator", "password": test_password}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


@pytest.mark.asyncio
async def test_login_wrong_password_401(client):
    response = await client.post(
        "/api/auth/login", json={"username": "operator", "password": "wrong-password"}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_unknown_user_401(client, test_password):
    response = await client.post(
        "/api/auth/login", json={"username": "ghost", "password": test_password}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_login_inactive_user_401(client, auth_headers, test_password):
    created = await client.post(
        "/api/users",
        json={
            "username": "blocked",
            "full_name": "Заблокированный пользователь",
            "password": test_password,
            "role_id": 3,
            "is_active": False,
        },
        headers=auth_headers["admin"],
    )
    assert created.status_code == 201
    response = await client.post(
        "/api/auth/login", json={"username": "blocked", "password": test_password}
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_returns_current_user_200(client, auth_headers):
    response = await client.get("/api/auth/me", headers=auth_headers["engineer"])
    assert response.status_code == 200
    body = response.json()
    assert body["username"] == "engineer"
    assert body["role"]["name"] == "Engineer"


@pytest.mark.asyncio
async def test_me_without_token_401(client):
    response = await client.get("/api/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_me_with_invalid_token_401(client):
    response = await client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.token"})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_rbac_operator_cannot_list_users_403(client, auth_headers):
    response = await client.get("/api/users", headers=auth_headers["operator"])
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_rbac_admin_lists_users_200(client, auth_headers, seeded):
    response = await client.get("/api/users", headers=auth_headers["admin"])
    assert response.status_code == 200
    assert len(response.json()) == len(seeded)


@pytest.mark.asyncio
async def test_rbac_operator_reads_equipment_200(client, auth_headers):
    response = await client.get("/api/equipment", headers=auth_headers["operator"])
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_rbac_engineer_cannot_create_user_403(client, auth_headers, test_password):
    response = await client.post(
        "/api/users",
        json={
            "username": "newbie",
            "full_name": "Новый пользователь",
            "password": test_password,
            "role_id": 1,
        },
        headers=auth_headers["engineer"],
    )
    assert response.status_code == 403
