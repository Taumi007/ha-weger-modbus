"""Fixtures: the control in memory, with words read from the real one."""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import patch

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.weger_modbus.const import CONF_UNIT_ID, DOMAIN

PATCH = "custom_components.weger_modbus"

HOLDING: dict[int, int | list[int]] = {
    159: 2,
    189: [200, 0, 200, 0, 200, 0, 200],
    409: [220, 350, 220, 270, 220, 250, 210, 250],
    1239: [12374, 12590, 11824, 12592, 21536, 29801, 28257, 43],
    1249: [12336, 12333, 12333, 12336, 23072, 11057, 50],
    2079: 5,
    2099: [1500, 0, 2500, 0, 500, 0, 500],
    2579: 5,
    2599: [1600, 0, 2000, 0, 1000, 0, 0, 0, 0, 0, 1600, 0, 2000, 0, 1100],
}

OFF: dict[int, int] = {
    29: 203,
    31: 180,
    33: 194,
    162: 2,
    189: 200,
    207: 32768,
    287: 32768,
    403: 222,
    404: 252,
    505: 32768,
    1201: 12345,
    2083: 12,
    2122: 616,
    2580: 2,
    2583: 12,
    2622: 616,
}

# Only zone 2, eco: the fan supplies four times the setpoint.
ECO: dict[int, int] = {
    **OFF,
    29: 118,
    160: 1,
    202: 6581,
    205: 48,
    207: 32776,
    208: 838,
    282: 1122,
    287: 32776,
    288: 402,
    505: 32776,
    506: 878,
    2581: 1,
    2582: 1,
    2583: 9,
    2599: 1600,
    2601: 1600,
}


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations: None) -> None:
    """Load the integration from this repository."""


@pytest.fixture
def unit() -> Generator[MockModbusUnit]:
    """The control; ``unit.writes`` lists what was written to it."""
    control = MockModbusConnection().for_unit(1)
    control.holding.update(HOLDING)
    control.input.update(OFF)

    class Temporary:
        async def __aenter__(self) -> MockModbusUnit:
            return control

        async def __aexit__(self, *args: object) -> None:
            return None

    control.writes = []
    control.on_write(lambda e: control.writes.append((e.address, *e.values)))
    with (
        patch(f"{PATCH}.coordinator.CONFIRM_DELAYS", (0, 0)),
        patch(f"{PATCH}.async_get_unit", return_value=control),
        patch(
            f"{PATCH}.config_flow.async_get_temporary_unit",
            side_effect=lambda *args: Temporary(),
        ),
    ):
        yield control


@pytest.fixture
def entry() -> MockConfigEntry:
    """The configured unit."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Weger Lüftung",
        unique_id="12345",
        data={CONF_HOST: "192.0.2.7", CONF_PORT: 502, CONF_UNIT_ID: 1},
        options={"zone_1": "Küche", "zone_2": "Restaurant"},
    )


@pytest.fixture
async def loaded(
    hass: HomeAssistant, unit: MockModbusUnit, entry: MockConfigEntry
) -> MockConfigEntry:
    """The unit after the first reading."""
    hass.config.language = "de"
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
