"""Tests with Home Assistant."""

from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from modbus_connection import ModbusConnectionError, ModbusExceptionError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    mock_restore_cache,
    mock_restore_cache_with_extra_data,
)

from custom_components.weger_modbus.catalog import POINTS
from custom_components.weger_modbus.const import DOMAIN
from custom_components.weger_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)

from .conftest import ECO

INPUT = {
    "host": " 192.0.2.7 ",
    "port": 502,
    "unit_id": 1,
    "zone_1": "Küche",
    "zone_2": "Restaurant",
}


class Refusal(ModbusExceptionError):
    """The device refuses an address."""

    def __init__(self) -> None:
        """Skip the arguments of the real one."""
        Exception.__init__(self, "illegal data address")


def state(hass: HomeAssistant, key: str) -> str:
    """Return the state of the entity with a key."""
    entities = er.async_get(hass)
    for platform in ("sensor", "binary_sensor", "number", "select"):
        if entity_id := entities.async_get_entity_id(platform, DOMAIN, f"12345_{key}"):
            return hass.states.get(entity_id).state
    raise AssertionError(key)


async def test_states(
    hass: HomeAssistant,
    unit: MockModbusUnit,
    loaded: MockConfigEntry,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Values while off, then with the restaurant on eco."""
    assert "deprecated" not in caplog.text
    room = hass.states.get(entity(hass, "climate", "room_temperature"))
    assert room.attributes["current_temperature"] == 19.4
    assert room.attributes["target_temp_high"] == 25
    assert state(hass, "outdoor_air_temperature") == "20.3"
    assert state(hass, "supply_fan") == "off"
    assert state(hass, "zone_1_damper") == "61.6"
    assert state(hass, "zone_2_schedule_mode") == "comfort"
    assert state(hass, "zone_2_local_mode") == "auto"
    assert state(hass, "zone_2_mode_source") == "remote_switch"

    unit.input.update({**ECO, 307: 32776, 308: 1000, 2083: 14})
    with patch(f"custom_components.{DOMAIN}.coordinator.time.monotonic") as clock:
        clock.return_value = 0
        await loaded.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert state(hass, "supply_airflow") == "6581"
        assert state(hass, "airflow_setpoint") == "1600"
        assert state(hass, "supply_fan_speed") == "83.8"
        assert state(hass, "extract_airflow_zone_2") == "1122"
        assert state(hass, "heating_output") == "87.8"
        assert state(hass, "extract_fan_zone_1") == "on"
        assert state(hass, "extract_fan_speed_zone_1") == "100.0"
        assert state(hass, "zone_1_mode_source") == "schedule"
        assert state(hass, "zone_2_zone_mode") == "eco"
        assert state(hass, "airflow_problem") == "off"
        clock.return_value = 130
        await loaded.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert state(hass, "airflow_problem") == "on"


async def test_registry(hass: HomeAssistant, loaded: MockConfigEntry) -> None:
    """Three devices with names; unproven points are disabled."""
    devices = dr.async_get(hass)
    main = devices.async_get_device_by_identifier((DOMAIN, "12345"), loaded.entry_id)
    zone = devices.async_get_child_device_by_identifier(
        (DOMAIN, "12345_zone_2"), loaded.entry_id
    )
    assert main.sw_version == "V0.10.01 Titan+"
    assert main.model_id == "00-0-000 Z1+2"
    assert zone.name == "Restaurant"
    assert zone.parent_device_id == main.id
    items = er.async_entries_for_config_entry(er.async_get(hass), loaded.entry_id)
    assert len(items) == len(POINTS) + 12
    disabled = {i.unique_id for i in items if i.disabled}
    assert "12345_cooling_output" in disabled
    names = {i.unique_id: i.original_name for i in items}
    assert [key for key, name in names.items() if name is None] == [
        "12345_zone_1_climate",
        "12345_zone_2_climate",
    ]
    assert names["12345_extract_airflow_zone_2"] == "Luftmenge Abluft Restaurant"
    assert names["12345_extract_fan_zone_1"] == "Abluftventilator Küche"


async def test_offline(
    hass: HomeAssistant, unit: MockModbusUnit, loaded: MockConfigEntry
) -> None:
    """Unavailable without an answer, back with the next one."""
    with patch.object(
        unit, "read_input_registers", side_effect=ModbusConnectionError("gone")
    ):
        await loaded.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert state(hass, "supply_airflow") == "unavailable"
    await loaded.runtime_data.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "supply_airflow") == "0"
    assert await hass.config_entries.async_unload(loaded.entry_id)


async def test_other_device_at_the_address(
    hass: HomeAssistant, unit: MockModbusUnit, entry: MockConfigEntry
) -> None:
    """Never show the values of another unit."""
    unit.input[1201] = 4711
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_flow(hass: HomeAssistant, unit: MockModbusUnit) -> None:
    """The display and a dead address are told apart; then it works."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    for error, text in (
        (Refusal(), "not_imperia"),
        (ModbusConnectionError("gone"), "cannot_connect"),
    ):
        with patch.object(unit, "read_holding_registers", side_effect=error):
            result = await hass.config_entries.flow.async_configure(
                result["flow_id"], INPUT
            )
        assert result["errors"] == {"base": text}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"host": "192.0.2.7", "port": 502, "unit_id": 1}
    assert result["options"] == {"zone_1": "Küche", "zone_2": "Restaurant"}
    await hass.async_block_till_done()

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["reason"] == "already_configured"


async def test_options_and_reconfigure(
    hass: HomeAssistant, loaded: MockConfigEntry
) -> None:
    """Names, interval and address can be changed."""
    result = await hass.config_entries.options.async_init(loaded.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"zone_1": "Küche", "zone_2": "Saal", "interval": 60, "oil_price": 1.05},
    )
    await hass.async_block_till_done()
    assert loaded.options["zone_2"] == "Saal"
    assert loaded.options["oil_price"] == 1.05
    assert loaded.options["efficiency"] == 90
    assert loaded.runtime_data.update_interval.total_seconds() == 60

    result = await loaded.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"host": "192.0.2.8", "port": 502, "unit_id": 1}
    )
    await hass.async_block_till_done()
    assert result["reason"] == "reconfigure_successful"
    assert loaded.data["host"] == "192.0.2.8"


async def test_diagnostics(hass: HomeAssistant, loaded: MockConfigEntry) -> None:
    """Raw words without the address."""
    data = await async_get_config_entry_diagnostics(hass, loaded)
    assert data["data"]["host"] == "**REDACTED**"
    assert data["registers"]["supply_air_temperature"]["word"] == 180


async def test_panel(
    hass: HomeAssistant,
    unit: MockModbusUnit,
    loaded: MockConfigEntry,
    hass_ws_client: object,
) -> None:
    """The panel gets entities and settings, and leaves with the unit."""
    assert "weger-modbus" in hass.data["frontend_panels"]
    unit.input.update(ECO)
    with patch(f"custom_components.{DOMAIN}.coordinator.time.monotonic") as clock:
        for clock.return_value in (0, 130):
            await loaded.runtime_data.async_refresh()
    await hass.async_block_till_done()
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/get"})
    result = (await client.receive_json())["result"]
    system = result["systems"][0]
    assert system["available"]
    assert system["zones"] == {"1": "Küche", "2": "Restaurant"}
    assert system["entities"]["supply_airflow"].startswith("sensor.")
    assert system["entities"]["zone_1_supply_airflow_eco"].startswith("number.")
    assert "pressure_eco" not in system["entities"]
    assert system["values"]["pressure_eco"] == 200
    assert system["read_only"]
    assert system["values"]["zone_1_supply_airflow_eco"] == 1500
    assert system["units"]["zone_1_supply_airflow_eco"] == "m³/h"

    # Data for the screenshots of tests/ui.
    if os.environ.get("UI_DUMP"):
        states = {s.entity_id: s.as_dict() for s in hass.states.async_all()}
        path = Path(__file__).parent / "ui" / "data.json"
        path.write_text(json.dumps({"get": result, "states": states}, default=str))

    assert await hass.config_entries.async_unload(loaded.entry_id)
    assert "weger-modbus" not in hass.data["frontend_panels"]


LOCK = "switch.weger_luftung_nur_lesen"


async def act(
    hass: HomeAssistant, entity_id: str, service: str, **data: object
) -> None:
    """Call a service of an entity."""
    await hass.services.async_call(
        entity_id.split(".")[0],
        service,
        {"entity_id": entity_id, **data},
        blocking=True,
    )


def entity(hass: HomeAssistant, platform: str, key: str) -> str:
    """Return the ID of an entity."""
    found = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"12345_{key}")
    assert found
    return found


async def test_read_only(
    hass: HomeAssistant, unit: MockModbusUnit, loaded: MockConfigEntry
) -> None:
    """Every way to write is blocked at first, also after a reload."""
    number = entity(hass, "number", "zone_2_supply_airflow_eco")
    select = entity(hass, "select", "zone_2_local_mode")
    calls = [
        (number, "set_value", {"value": 1500}),
        (select, "select_option", {"option": "eco"}),
        (entity(hass, "climate", "zone_2_climate"), "turn_off", {}),
        (
            entity(hass, "climate", "room_temperature"),
            "set_temperature",
            {"target_temp_low": 21, "target_temp_high": 26},
        ),
    ]
    for _ in range(2):
        assert hass.states.get(LOCK).state == "on"
        for entity_id, service, data in calls:
            with pytest.raises(ServiceValidationError):
                await act(hass, entity_id, service, **data)
        await hass.config_entries.async_reload(loaded.entry_id)
        await hass.async_block_till_done()
    assert unit.writes == []


@pytest.mark.parametrize(
    ("before", "after"), [("off", "off"), ("unavailable", "on"), ("on", "on")]
)
async def test_lock_is_restored(
    hass: HomeAssistant,
    unit: MockModbusUnit,
    entry: MockConfigEntry,
    before: str,
    after: str,
) -> None:
    """Only a clear "off" keeps writing allowed."""
    hass.config.language = "de"
    mock_restore_cache(hass, [State(LOCK, before)])
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(LOCK).state == after


async def test_write(
    hass: HomeAssistant, unit: MockModbusUnit, loaded: MockConfigEntry
) -> None:
    """Settings, modes and temperatures reach the right register."""
    await act(hass, LOCK, "turn_off")
    number = entity(hass, "number", "zone_2_supply_airflow_eco")
    zone = entity(hass, "climate", "zone_2_climate")
    room = entity(hass, "climate", "room_temperature")
    await act(hass, number, "set_value", value=1450)
    await act(hass, number, "set_value", value=1450)  # no second write
    await act(hass, zone, "set_preset_mode", preset_mode="eco")
    assert hass.states.get(zone).state == "heat_cool"
    assert hass.states.get(zone).attributes["preset_mode"] == "eco"
    await act(hass, zone, "set_hvac_mode", hvac_mode="heat_cool")
    await act(hass, zone, "turn_off")
    await act(hass, zone, "turn_on")
    assert hass.states.get(zone).state == "auto"
    assert unit.writes == [(2599, 1450), (2579, 1), (2579, 2), (2579, 0), (2579, 5)]

    unit.writes.clear()
    # 22/25 to 26/28: cooling first, so they never cross.
    await act(hass, room, "set_temperature", target_temp_low=26, target_temp_high=28)
    await act(hass, room, "set_temperature", target_temp_low=20.5, target_temp_high=24)
    assert unit.writes == [(414, 280), (413, 260), (413, 205), (414, 240)]
    assert hass.states.get(room).attributes["target_temp_low"] == 20.5
    with pytest.raises(ServiceValidationError):
        await act(
            hass,
            entity(hass, "number", "heating_comfort"),
            "set_value",
            value=23.5,
        )


async def test_write_not_taken(
    hass: HomeAssistant, unit: MockModbusUnit, loaded: MockConfigEntry
) -> None:
    """A value the control does not report back is an error."""
    await act(hass, LOCK, "turn_off")
    number = entity(hass, "number", "zone_2_supply_airflow_eco")
    with (
        patch.object(unit, "write_register"),
        pytest.raises(HomeAssistantError, match=r"[Dd]isplay"),
    ):
        await act(hass, number, "set_value", value=1450)
    assert hass.states.get(number).state == "1600"


async def test_settings_were_sensors(
    hass: HomeAssistant, unit: MockModbusUnit, entry: MockConfigEntry
) -> None:
    """The first version's sensors and zone devices are taken over."""
    entry.add_to_hass(hass)
    devices, entities = dr.async_get(hass), er.async_get(hass)
    old = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, "12345_zone_2")},
        name="Lüftung Restaurant",
    )
    key = "12345_zone_2_supply_airflow_eco"
    entities.async_get_or_create("sensor", DOMAIN, key, config_entry=entry)
    # Disabled by default until 0.1.0-beta.2.
    speed = entities.async_get_or_create(
        "sensor",
        DOMAIN,
        "12345_extract_fan_speed_zone_1",
        config_entry=entry,
        disabled_by=er.RegistryEntryDisabler.INTEGRATION,
    )
    devices._live_device_ids.clear()  # as after the restart an update needs
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entities.async_get_entity_id("sensor", DOMAIN, key) is None
    assert hass.states.get(speed.entity_id)
    zone = devices.async_get_child_device_by_identifier(
        (DOMAIN, "12345_zone_2"), entry.entry_id
    )
    assert zone.id == old.id


async def test_heat(
    hass: HomeAssistant, unit: MockModbusUnit, entry: MockConfigEntry
) -> None:
    """The heat of the air: power, and energy that continues after a restart."""
    er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, "12345_zone_2_heat_energy", suggested_object_id="heat"
    )
    mock_restore_cache_with_extra_data(
        hass,
        [
            (
                State("sensor.heat", "100"),
                {"native_value": 100.0, "native_unit_of_measurement": "kWh"},
            )
        ],
    )
    entry.add_to_hass(hass)
    unit.input.update({**ECO, 31: 218, 202: 6000, 2099: 4800})
    with (
        patch(f"custom_components.{DOMAIN}.sensor.time.monotonic") as clock,
    ):
        clock.return_value = 0
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert state(hass, "heat_power") == "20400"  # 6000 m³/h warmed by 10 K
        assert state(hass, "zone_1_heat_power") == "15300"
        assert state(hass, "zone_2_heat_power") == "5100"
        assert state(hass, "zone_2_heat_energy") == "100.0"
        clock.return_value = 180
        await entry.runtime_data.async_refresh()
        assert state(hass, "zone_2_heat_energy") == "100.255"
        assert state(hass, "heat_energy") == "1.02"
        # Nobody knows what happened in a long gap.
        clock.return_value = 9000
        await entry.runtime_data.async_refresh()
        assert state(hass, "heat_energy") == "1.02"
        unit.input[505] = 32768
        clock.return_value = 9030
        await entry.runtime_data.async_refresh()
        assert state(hass, "heat_power") == "0"
        assert float(state(hass, "heat_energy")) == pytest.approx(1.105)
