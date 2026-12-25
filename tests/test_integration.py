"""Tests with Home Assistant."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from modbus_connection import ModbusConnectionError, ModbusExceptionError
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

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
    for platform in ("sensor", "binary_sensor"):
        if entity_id := entities.async_get_entity_id(platform, DOMAIN, f"12345_{key}"):
            return hass.states.get(entity_id).state
    raise AssertionError(key)


async def test_states(
    hass: HomeAssistant, unit: MockModbusUnit, loaded: MockConfigEntry
) -> None:
    """Values while off, then with the restaurant on eco."""
    assert state(hass, "outdoor_air_temperature") == "20.3"
    assert state(hass, "supply_fan") == "off"
    assert state(hass, "zone_1_damper") == "61.6"
    assert state(hass, "zone_2_schedule_mode") == "comfort"
    assert state(hass, "zone_2_local_mode") == "auto"
    assert state(hass, "zone_2_mode_source") == "remote_switch"

    unit.input.update(ECO)
    with patch(f"custom_components.{DOMAIN}.coordinator.time.monotonic") as clock:
        clock.return_value = 0
        await loaded.runtime_data.async_refresh()
        await hass.async_block_till_done()
        assert state(hass, "supply_airflow") == "6581"
        assert state(hass, "airflow_setpoint") == "1600"
        assert state(hass, "supply_fan_speed") == "83.8"
        assert state(hass, "extract_airflow_zone_2") == "1122"
        assert state(hass, "heating_output") == "87.8"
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
    zone = devices.async_get_device_by_identifier(
        (DOMAIN, "12345_zone_2"), loaded.entry_id
    )
    assert main.sw_version == "V0.10.01 Titan+"
    assert main.model_id == "00-0-000 Z1+2"
    assert zone.name == "Lüftung Restaurant"
    assert zone.via_device_id == main.id
    items = er.async_entries_for_config_entry(er.async_get(hass), loaded.entry_id)
    assert len(items) == len(POINTS) + 2
    disabled = {i.unique_id for i in items if i.disabled}
    assert "12345_cooling_output" in disabled
    names = {i.unique_id: i.original_name for i in items}
    assert None not in names.values()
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
        result["flow_id"], {"zone_1": "Küche", "zone_2": "Saal", "interval": 60}
    )
    await hass.async_block_till_done()
    assert loaded.options["zone_2"] == "Saal"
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
