"""Fans, heating, cooling and the airflow problem."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .catalog import POINTS, Kind
from .coordinator import WegerConfigEntry
from .entity import WegerEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WegerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the binary sensors."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(
                RunningSensor(coordinator, key, point)
                for key, point in POINTS.items()
                if point.kind is Kind.RUNNING
            ),
            AirflowProblem(coordinator, "airflow_problem"),
        ]
    )


class RunningSensor(WegerEntity, BinarySensorEntity):
    """Whether a part runs."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    @property
    def is_on(self) -> bool:
        """Return the state."""
        return self.value


class AirflowProblem(RunningSensor):
    """Whether far more air is supplied than the zones ask for."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM
