"""Settings: airflows and room temperatures of each mode."""

from __future__ import annotations

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import EntityCategory, UnitOfTemperature, UnitOfVolumeFlowRate
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .catalog import POINTS, Kind, Point
from .coordinator import WegerConfigEntry, WegerCoordinator
from .entity import WegerEntity

PARALLEL_UPDATES = 1

KINDS = {
    Kind.TEMPERATURE: NumberEntityDescription(
        key=Kind.TEMPERATURE,
        device_class=NumberDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    ),
    Kind.AIRFLOW: NumberEntityDescription(
        key=Kind.AIRFLOW,
        device_class=NumberDeviceClass.VOLUME_FLOW_RATE,
        native_unit_of_measurement=UnitOfVolumeFlowRate.CUBIC_METERS_PER_HOUR,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WegerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the settings."""
    async_add_entities(
        WegerNumber(entry.runtime_data, key, point)
        for key, point in POINTS.items()
        if point.limits
    )


class WegerNumber(WegerEntity, NumberEntity):
    """A setting."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX

    def __init__(self, coordinator: WegerCoordinator, key: str, point: Point) -> None:
        """Initialize."""
        super().__init__(coordinator, key, point)
        self.entity_description = KINDS[point.kind]
        assert point.limits
        (
            self._attr_native_min_value,
            self._attr_native_max_value,
            self._attr_native_step,
        ) = point.limits

    @property
    def native_value(self) -> float:
        """Return the setting."""
        return self.value

    async def async_set_native_value(self, value: float) -> None:
        """Change the setting."""
        await self.coordinator.async_write(self.key, value)
