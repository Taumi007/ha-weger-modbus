"""Reads the ventilation unit and writes its settings."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import timedelta
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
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
    encode,
    heat_power,
    plan_blocks,
    total_setpoint,
)
from .const import CONF_INTERVAL, DEFAULT_INTERVAL, DOMAIN, LOGGER

TIMEOUT = 5.0
CONFIRM_DELAYS = (0.2, 0.5, 1.0, 2.0)
MIN_GAP = 1.0
"""Kelvin between heating and cooling."""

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
        self.read_only = True
        self._write_lock = asyncio.Lock()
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
        heat = heat_power(values)
        values |= {f"zone_{zone}_heat_power": power for zone, power in heat.items()}
        values["heat_power"] = sum(heat.values())
        values["airflow_problem"] = self._watch.update(values, time.monotonic())
        return values

    @staticmethod
    def _failed(err: ModbusError) -> UpdateFailed:
        return UpdateFailed(
            translation_domain=DOMAIN,
            translation_key="no_answer",
            translation_placeholders={"error": str(err) or type(err).__name__},
        )

    # ── Writing ─────────────────────────────────────────────────────────────
    async def async_write(self, key: str, value: float | str) -> None:
        """Change a setting and wait until the control reports it."""
        self._check_writable()
        kind, _, level = key.partition("_")
        if kind in ("heating", "cooling") and POINTS[key].limits:
            pair = {
                name: self.data[f"{name}_{level}"] for name in ("heating", "cooling")
            } | {kind: float(value)}
            self._check_gap(pair["heating"], pair["cooling"])
        async with self._write_lock:
            await self._async_write(key, value)

    async def async_write_temperatures(
        self, level: str, heating: float, cooling: float
    ) -> None:
        """Change both temperatures of a mode; they never cross in between."""
        self._check_writable()
        self._check_gap(heating, cooling)
        new = [(f"heating_{level}", heating), (f"cooling_{level}", cooling)]
        if heating >= self.data[f"cooling_{level}"]:
            new.reverse()
        async with self._write_lock:
            for key, value in new:
                await self._async_write(key, value)

    def _check_writable(self) -> None:
        if self.read_only:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="read_only"
            )

    @staticmethod
    def _check_gap(heating: float, cooling: float) -> None:
        if cooling - heating < MIN_GAP:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="temperatures_cross"
            )

    async def _async_write(self, key: str, value: float | str) -> None:
        point = POINTS[key]
        try:
            word = encode(point, value)
        except ValueError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_value"
            ) from err
        try:
            # The control stores settings permanently: never write in vain.
            if not await self._async_holds(point.address, word):
                LOGGER.info("Writing %s = %s (%s)", key, value, point.address)
                await self.unit.write_register(point.address, word)
                await self._async_confirm(point.address, word)
        except ModbusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
                translation_placeholders={"error": str(err) or type(err).__name__},
            ) from err
        self.words[key] = word
        self.async_set_updated_data({**self.data, key: decode(point, word)})

    async def _async_holds(self, address: int, word: int) -> bool:
        return await self.unit.read_holding_registers(address, 1) == [word]

    async def _async_confirm(self, address: int, word: int) -> None:
        for delay in CONFIRM_DELAYS:
            await asyncio.sleep(delay)
            if await self._async_holds(address, word):
                return
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="write_not_taken"
        )
