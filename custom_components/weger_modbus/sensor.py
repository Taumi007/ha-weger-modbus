"""Sensors."""

from __future__ import annotations

import time
from typing import Any

from homeassistant.components.sensor import (
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .catalog import MODES, POINTS, SOURCES, ZONES, Kind, Point
from .coordinator import WegerConfigEntry, WegerCoordinator
from .entity import WegerEntity

PARALLEL_UPDATES = 0

KINDS = {
    Kind.TEMPERATURE: SensorEntityDescription(
        key=Kind.TEMPERATURE,
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    Kind.PERCENT: SensorEntityDescription(
        key=Kind.PERCENT,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
    ),
    Kind.AIRFLOW: SensorEntityDescription(
        key=Kind.AIRFLOW,
        device_class=SensorDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    Kind.PRESSURE: SensorEntityDescription(
        key=Kind.PRESSURE,
        device_class=SensorDeviceClass.PRESSURE,
        native_unit_of_measurement=UnitOfPressure.PA,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    ),
    Kind.MODE: SensorEntityDescription(
        key=Kind.MODE,
        device_class=SensorDeviceClass.ENUM,
        options=list(MODES.values()),
    ),
    Kind.SOURCE: SensorEntityDescription(
        key=Kind.SOURCE,
        device_class=SensorDeviceClass.ENUM,
        options=list(SOURCES.values()),
    ),
}

HEAT_POWER = SensorEntityDescription(
    key="heat_power",
    device_class=SensorDeviceClass.POWER,
    native_unit_of_measurement=UnitOfPower.WATT,
    state_class=SensorStateClass.MEASUREMENT,
    suggested_display_precision=0,
)
HEAT_ENERGY = SensorEntityDescription(
    key="heat_energy",
    device_class=SensorDeviceClass.ENERGY,
    native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
    state_class=SensorStateClass.TOTAL_INCREASING,
    suggested_display_precision=1,
)
MAX_GAP = 300
"""Seconds between two readings that still count for the energy."""


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WegerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(
                WegerSensor(coordinator, key, KINDS[point.kind], point)
                for key, point in POINTS.items()
                if point.kind in KINDS and not point.writable
            ),
            WegerSensor(coordinator, "airflow_setpoint", KINDS[Kind.AIRFLOW]),
            *(
                kind(coordinator, f"{prefix}{description.key}", description, zone=zone)
                for kind, description in (
                    (WegerSensor, HEAT_POWER),
                    (HeatEnergySensor, HEAT_ENERGY),
                )
                for prefix, zone in (
                    ("", None),
                    *((f"zone_{zone}_", zone) for zone in ZONES),
                )
            ),
        ]
    )


class WegerSensor(WegerEntity, SensorEntity):
    """A value."""

    def __init__(
        self,
        coordinator: WegerCoordinator,
        key: str,
        description: SensorEntityDescription,
        point: Point | None = None,
        zone: int | None = None,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, key, point, zone)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the value."""
        return self.value

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Add the code, which also identifies a mode unknown here."""
        if self.device_class is SensorDeviceClass.ENUM:
            return {"code": self.coordinator.words[self.key]}
        return None


class HeatEnergySensor(WegerSensor, RestoreSensor):
    """Adds up the heat power; keeps its total over a restart."""

    _total = 0.0
    _last: tuple[float, float] | None = None

    @property
    def _power(self) -> float:
        return self.coordinator.data[self.key.replace("energy", "power")]

    async def async_added_to_hass(self) -> None:
        """Continue with the last total."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_sensor_data()) and last.native_value:
            self._total = float(last.native_value)  # type: ignore[arg-type]
        self._last = (time.monotonic(), self._power)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Add the heat since the last reading, unless readings are missing."""
        if self.coordinator.last_update_success:
            now, power = time.monotonic(), self._power
            limit = max(MAX_GAP, 2 * self.coordinator.update_interval.total_seconds())
            if self._last and now - self._last[0] <= limit:
                mean = (self._last[1] + power) / 2
                self._total += mean * (now - self._last[0]) / 3_600_000
            self._last = (now, power)
        super()._handle_coordinator_update()

    @property
    def native_value(self) -> float:
        """Return the total."""
        return round(self._total, 3)
