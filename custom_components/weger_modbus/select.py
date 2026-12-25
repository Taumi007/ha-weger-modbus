"""The mode of a zone, as set at the display."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .catalog import POINTS, SELECTABLE
from .coordinator import WegerConfigEntry
from .entity import WegerEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WegerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add a select for each zone."""
    async_add_entities(
        ModeSelect(entry.runtime_data, key, point)
        for key, point in POINTS.items()
        if point.selectable
    )


class ModeSelect(WegerEntity, SelectEntity):
    """The mode of a zone."""

    @property
    def options(self) -> list[str]:
        """Return the modes; one set at the display is added while it lasts."""
        extra = [self.value] if self.value and self.value not in SELECTABLE else []
        return [*SELECTABLE, *extra]

    @property
    def current_option(self) -> str | None:
        """Return the mode."""
        return self.value

    async def async_select_option(self, option: str) -> None:
        """Set the mode."""
        await self.coordinator.async_write(self.key, option)
