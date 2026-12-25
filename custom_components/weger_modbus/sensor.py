"""Sensors."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfPressure,
    UnitOfTemperature,
    UnitOfVolumeFlowRate,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .catalog import MODES, POINTS, SOURCES, Kind, Point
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
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, key, point)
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
