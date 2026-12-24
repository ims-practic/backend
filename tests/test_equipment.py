"""CRUD оборудования: создание, чтение, изменение, архивирование."""

import pytest

EQUIPMENT_PAYLOAD = {
    "name": "Паровая турбина №1",
    "equipment_type": "steam_turbine",
    "location": "Блок 1, узел 1",
    "description": "Демонстрационное оборудование",
}


async def create_equipment(client, headers, **overrides) -> dict:
    """Создание оборудования через API, возвращает тело ответа."""
    response = await client.post(
        "/api/equipment", json={**EQUIPMENT_PAYLOAD, **overrides}, headers=headers
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_create_equipment_201(client, auth_headers):
    body = await create_equipment(client, auth_headers["engineer"])
    assert body["id"] > 0
    assert body["name"] == EQUIPMENT_PAYLOAD["name"]
    assert body["status"] is True


@pytest.mark.asyncio
async def test_create_duplicate_name_409(client, auth_headers):
    await create_equipment(client, auth_headers["engineer"])
    response = await client.post(
        "/api/equipment", json=EQUIPMENT_PAYLOAD, headers=auth_headers["engineer"]
    )
    assert response.status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "patch",
    [{"name": ""}, {"equipment_type": ""}, {"location": ""}, {"status": "not-a-bool"}],
)
async def test_create_invalid_payload_422(client, auth_headers, patch):
    response = await client.post(
        "/api/equipment", json={**EQUIPMENT_PAYLOAD, **patch}, headers=auth_headers["engineer"]
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_equipment_forbidden_for_operator_403(client, auth_headers):
    response = await client.post(
        "/api/equipment", json=EQUIPMENT_PAYLOAD, headers=auth_headers["operator"]
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_list_equipment_200(client, auth_headers):
    await create_equipment(client, auth_headers["engineer"])
    await create_equipment(client, auth_headers["engineer"], name="Циркуляционный насос")
    response = await client.get("/api/equipment", headers=auth_headers["operator"])
    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_get_equipment_by_id_200(client, auth_headers):
    body = await create_equipment(client, auth_headers["engineer"])
    response = await client.get(f"/api/equipment/{body['id']}", headers=auth_headers["operator"])
    assert response.status_code == 200
    assert response.json()["id"] == body["id"]


@pytest.mark.asyncio
async def test_get_equipment_not_found_404(client, auth_headers):
    response = await client.get("/api/equipment/999", headers=auth_headers["operator"])
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_patch_equipment_200(client, auth_headers):
    body = await create_equipment(client, auth_headers["engineer"])
    response = await client.patch(
        f"/api/equipment/{body['id']}",
        json={"location": "Блок 2"},
        headers=auth_headers["engineer"],
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["location"] == "Блок 2"
    assert updated["name"] == body["name"]


@pytest.mark.asyncio
async def test_patch_rename_to_existing_name_409(client, auth_headers):
    first = await create_equipment(client, auth_headers["engineer"])
    await create_equipment(client, auth_headers["engineer"], name="Циркуляционный насос")
    response = await client.patch(
        f"/api/equipment/{first['id']}",
        json={"name": "Циркуляционный насос"},
        headers=auth_headers["engineer"],
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_patch_equipment_not_found_404(client, auth_headers):
    response = await client.patch(
        "/api/equipment/999", json={"location": "Блок 2"}, headers=auth_headers["engineer"]
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_archives_equipment_204(client, auth_headers):
    body = await create_equipment(client, auth_headers["engineer"])
    response = await client.delete(f"/api/equipment/{body['id']}", headers=auth_headers["admin"])
    assert response.status_code == 204
    # Мягкое архивирование: запись остаётся, status становится False.
    get_response = await client.get(
        f"/api/equipment/{body['id']}", headers=auth_headers["operator"]
    )
    assert get_response.status_code == 200
    assert get_response.json()["status"] is False


@pytest.mark.asyncio
async def test_delete_equipment_not_found_404(client, auth_headers):
    response = await client.delete("/api/equipment/999", headers=auth_headers["admin"])
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_equipment_forbidden_for_engineer_403(client, auth_headers):
    body = await create_equipment(client, auth_headers["engineer"])
    response = await client.delete(f"/api/equipment/{body['id']}", headers=auth_headers["engineer"])
    assert response.status_code == 403
