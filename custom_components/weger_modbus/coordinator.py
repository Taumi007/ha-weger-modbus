"""Reads the ventilation unit. Nothing here writes."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from modbus_connection import ModbusError, ModbusUnit

from .catalog import (
    POINTS,
    PROJECT,
    SERIAL,
    VERSION,
    AirflowWatch,
    Table,
    decode,
    decode_text,
    plan_blocks,
    total_setpoint,
)
from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN, LOGGER

TIMEOUT = 5.0

type WegerConfigEntry = ConfigEntry[WegerCoordinator]


@dataclass(frozen=True)
class Identity:
    """What the control says about itself."""

    serial: str
    version: str
    project: str


async def async_read(
    unit: ModbusUnit, table: Table, address: int, count: int
) -> list[int]:
    """Read registers."""
    if table is Table.INPUT:
        return await unit.read_input_registers(address, count)
    return await unit.read_holding_registers(address, count)


async def async_identify(unit: ModbusUnit) -> Identity | None:
    """Return who answers, None if it is no Imperia control.

    The display answers too, but has no registers above 998 and refuses this.
    """
    version = decode_text(await async_read(unit, Table.HOLDING, *VERSION))
    project = decode_text(await async_read(unit, Table.HOLDING, *PROJECT))
    serial = (await async_read(unit, Table.INPUT, SERIAL, 1))[0]
    if not serial or not version.startswith("V"):
        return None
    return Identity(str(serial), version, project)


class WegerCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """All values by key."""

    config_entry: WegerConfigEntry

    def __init__(
        self, hass: HomeAssistant, entry: WegerConfigEntry, unit: ModbusUnit
    ) -> None:
        """Initialize."""
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=timedelta(
                seconds=entry.options.get(CONF_INTERVAL, DEFAULT_INTERVAL)
            ),
        )
        self.unit = unit
        self.identity: Identity
        self.device_id: str | None = None
        self.words: dict[str, int] = {}
        self._blocks = plan_blocks(POINTS.values())
        self._watch = AirflowWatch()

    async def _async_setup(self) -> None:
        """Make sure it is still the same control."""
        try:
            identity = await async_identify(self.unit)
        except ModbusError as err:
            raise self._failed(err) from err
        if identity is None or identity.serial != self.config_entry.unique_id:
            raise UpdateFailed(
                translation_domain=DOMAIN, translation_key="wrong_device"
            )
        self.identity = identity

    async def _async_update_data(self) -> dict[str, Any]:
        """Read everything."""
        found: dict[tuple[Table, int], int] = {}
        try:
            for table, address, count in self._blocks:
                words = await async_read(self.unit, table, address, count)
                found |= {(table, address + i): word for i, word in enumerate(words)}
        except ModbusError as err:
            raise self._failed(err) from err
        self.words = {
            key: found[point.table, point.address] for key, point in POINTS.items()
        }
        values: dict[str, Any] = {
            key: decode(point, self.words[key]) for key, point in POINTS.items()
        }
        values["airflow_setpoint"] = total_setpoint(values)
        values["airflow_problem"] = self._watch.update(values, time.monotonic())
        return values

    @staticmethod
    def _failed(err: ModbusError) -> UpdateFailed:
        return UpdateFailed(
            translation_domain=DOMAIN,
            translation_key="no_answer",
            translation_placeholders={"error": str(err) or type(err).__name__},
        )
