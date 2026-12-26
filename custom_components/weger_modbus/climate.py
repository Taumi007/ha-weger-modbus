"""Thermostats: one for the temperatures of the unit, one for each zone.

The zones share the temperatures, so only the unit's thermostat has setpoints.
"""

from __future__ import annotations

from typing import Any, ClassVar

from homeassistant.components.climate import (
    ATTR_TARGET_TEMP_HIGH,
    ATTR_TARGET_TEMP_LOW,
    PRESET_COMFORT,
    PRESET_ECO,
    PRESET_NONE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.const import PRECISION_TENTHS, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .catalog import POINTS, TEMPERATURE_LIMITS, ZONES
from .coordinator import WegerConfigEntry, WegerCoordinator
from .entity import WegerEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WegerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the thermostats."""
    coordinator = entry.runtime_data
    async_add_entities(
        [UnitClimate(coordinator), *(ZoneClimate(coordinator, zone) for zone in ZONES)]
    )


class WegerClimate(WegerEntity, ClimateEntity):
    """What the thermostats have in common."""

    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_precision = PRECISION_TENTHS

    def _action(self, active: bool) -> HVACAction:
        """Return what the air does; the fan serves all zones."""
        data = self.coordinator.data
        if not active:
            return HVACAction.OFF
        if not data["supply_fan"]:
            return HVACAction.IDLE
        if data["heating"]:
            return HVACAction.HEATING
        return HVACAction.COOLING if data["cooling"] else HVACAction.FAN


class UnitClimate(WegerClimate):
    """The room temperatures of the current mode."""

    _attr_hvac_modes: ClassVar = [HVACMode.HEAT_COOL]
    _attr_hvac_mode = HVACMode.HEAT_COOL
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE_RANGE
    _attr_min_temp, _attr_max_temp, _attr_target_temperature_step = TEMPERATURE_LIMITS

    def __init__(self, coordinator: WegerCoordinator) -> None:
        """Initialize."""
        super().__init__(coordinator, "room_temperature")

    @property
    def _level(self) -> str:
        mode = self.coordinator.data["mode"]
        return mode if f"heating_{mode}" in POINTS else "comfort"

    @property
    def hvac_action(self) -> HVACAction:
        """Return what the unit does."""
        data = self.coordinator.data
        return self._action(any(data[f"zone_{z}_zone_mode"] != "off" for z in ZONES))

    @property
    def native_current_temperature(self) -> float:
        """Return the temperature of the extract air."""
        return self.coordinator.data["extract_air_temperature"]

    @property
    def native_target_temperature_low(self) -> float:
        """Return where heating starts."""
        return self.coordinator.data[f"heating_{self._level}"]

    @property
    def native_target_temperature_high(self) -> float:
        """Return where cooling starts."""
        return self.coordinator.data[f"cooling_{self._level}"]

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Tell which mode the setpoints belong to."""
        return {"setpoints_of": self._level}

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set the temperatures of the current mode."""
        await self.coordinator.async_write_temperatures(
            self._level, kwargs[ATTR_TARGET_TEMP_LOW], kwargs[ATTR_TARGET_TEMP_HIGH]
        )


class ZoneClimate(WegerClimate):
    """The mode of a zone: by schedule, eco, comfort or off."""

    _attr_hvac_modes: ClassVar = [HVACMode.OFF, HVACMode.HEAT_COOL, HVACMode.AUTO]
    _attr_preset_modes: ClassVar = [PRESET_NONE, PRESET_ECO, PRESET_COMFORT]
    _attr_supported_features = (
        ClimateEntityFeature.PRESET_MODE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    def __init__(self, coordinator: WegerCoordinator, zone: int) -> None:
        """Initialize."""
        self._mode_key = f"zone_{zone}_local_mode"
        super().__init__(coordinator, f"zone_{zone}_climate", POINTS[self._mode_key])
        self._attr_translation_key = "zone"
        self._attr_name = None
        self._zone = zone

    @property
    def _local(self) -> str | None:
        return self.coordinator.data[self._mode_key]

    @property
    def hvac_mode(self) -> HVACMode | None:
        """Return the mode."""
        if self._local is None:
            return None
        return {"off": HVACMode.OFF, "auto": HVACMode.AUTO}.get(
            self._local, HVACMode.HEAT_COOL
        )

    @property
    def hvac_action(self) -> HVACAction:
        """Return what the zone gets."""
        mode = self.coordinator.data[f"zone_{self._zone}_zone_mode"]
        return self._action(mode != "off")

    @property
    def preset_mode(self) -> str:
        """Return the fixed level; none while the schedule decides."""
        return self._local if self._local in (PRESET_ECO, PRESET_COMFORT) else "none"

    @property
    def native_current_temperature(self) -> float | None:
        """Return the extract air temperature, which only zone 2 has."""
        if self._zone == 2:
            return self.coordinator.data["extract_air_temperature"]
        return None

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set the mode; a fixed one starts with comfort."""
        await self._async_set(
            {HVACMode.OFF: "off", HVACMode.AUTO: "auto"}.get(hvac_mode, "comfort")
        )

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set a fixed level or return to the schedule."""
        await self._async_set("auto" if preset_mode == PRESET_NONE else preset_mode)

    async def async_turn_on(self) -> None:
        """Let the schedule decide."""
        await self._async_set("auto")

    async def async_turn_off(self) -> None:
        """Switch the zone off."""
        await self._async_set("off")

    async def _async_set(self, mode: str) -> None:
        await self.coordinator.async_write(self._mode_key, mode)
