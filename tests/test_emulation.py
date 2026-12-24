"""Эмуляция датчиков: запуск, остановка, конфликты и права доступа."""

import asyncio

import pytest
import pytest_asyncio
from emulator.engine import EmulatorEngine

EQUIPMENT_PAYLOAD = {
    "name": "Циркуляционный насос",
    "equipment_type": "pump",
    "location": "Блок 2",
}
SENSOR_PAYLOAD = {
    "name": "Температура подшипника",
    "signal_type": "temperature",
    "unit": "C",
    "min_value": 0,
    "max_value": 100,
    "warning_threshold": 60,
    "critical_threshold": 80,
    "sampling_interval": 1,
}


@pytest_asyncio.fixture
async def emu(client, seeded, session_factory, monkeypatch):
    """Клиент приложения и инертный эмулятор: свежий движок, тестовая БД.

    Настоящий цикл _run использует случайные значения и рассылку WebSocket,
    из-за чего тесты зависели бы от случайностей и фоновых задач.
    """
    fresh_engine = EmulatorEngine()

    async def inert_run(self, sensor_id, session_id):
        await asyncio.sleep(3600)  # задача отменяется остановкой или фикстурой

    monkeypatch.setattr("emulator.engine.emulator_engine", fresh_engine)
    monkeypatch.setattr("routers.sensors.emulator_engine", fresh_engine)
    monkeypatch.setattr("emulator.engine.SessionLocal", session_factory)
    monkeypatch.setattr(EmulatorEngine, "_run", inert_run)
    yield client
    pending = list(fresh_engine.tasks.values())
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)
    fresh_engine.tasks.clear()


async def create_equipment(client, headers) -> int:
    response = await client.post("/api/equipment", json=EQUIPMENT_PAYLOAD, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


async def create_sensor(client, headers, equipment_id, **overrides) -> int:
    payload = {**SENSOR_PAYLOAD, "equipment_id": equipment_id, **overrides}
    response = await client.post("/api/sensors", json=payload, headers=headers)
    assert response.status_code == 201
    return response.json()["id"]


@pytest.mark.asyncio
async def test_start_emulation_200(emu, auth_headers):
    equipment_id = await create_equipment(emu, auth_headers["engineer"])
    sensor_id = await create_sensor(emu, auth_headers["engineer"], equipment_id)
    response = await emu.post(f"/api/sensors/{sensor_id}/start", headers=auth_headers["engineer"])
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "running"
    assert body["session_id"] > 0


@pytest.mark.asyncio
async def test_start_again_returns_409(emu, auth_headers):
    equipment_id = await create_equipment(emu, auth_headers["engineer"])
    sensor_id = await create_sensor(emu, auth_headers["engineer"], equipment_id)
    headers = auth_headers["engineer"]
    first = await emu.post(f"/api/sensors/{sensor_id}/start", headers=headers)
    assert first.status_code == 200
    response = await emu.post(f"/api/sensors/{sensor_id}/start", headers=headers)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_start_disabled_sensor_409(emu, auth_headers):
    equipment_id = await create_equipment(emu, auth_headers["engineer"])
    sensor_id = await create_sensor(emu, auth_headers["engineer"], equipment_id, is_enabled=False)
    response = await emu.post(f"/api/sensors/{sensor_id}/start", headers=auth_headers["engineer"])
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_start_missing_sensor_404(emu, auth_headers):
    response = await emu.post("/api/sensors/999/start", headers=auth_headers["engineer"])
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_stop_emulation_200(emu, auth_headers):
    equipment_id = await create_equipment(emu, auth_headers["engineer"])
    sensor_id = await create_sensor(emu, auth_headers["engineer"], equipment_id)
    headers = auth_headers["engineer"]
    start = await emu.post(f"/api/sensors/{sensor_id}/start", headers=headers)
    assert start.status_code == 200
    response = await emu.post(f"/api/sensors/{sensor_id}/stop", headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "stopped"
    # Повторная остановка: запущенной сессии уже нет.
    response = await emu.post(f"/api/sensors/{sensor_id}/stop", headers=headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_stop_without_session_404(emu, auth_headers):
    response = await emu.post("/api/sensors/999/stop", headers=auth_headers["engineer"])
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_emulation_forbidden_for_operator_403(emu, auth_headers):
    response = await emu.post("/api/sensors/1/start", headers=auth_headers["operator"])
    assert response.status_code == 403
