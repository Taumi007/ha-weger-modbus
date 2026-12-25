"""The write protection."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import STATE_OFF, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .coordinator import WegerConfigEntry
from .entity import WegerEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WegerConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the switch."""
    async_add_entities([ReadOnlySwitch(entry.runtime_data, "read_only")])


class ReadOnlySwitch(WegerEntity, SwitchEntity, RestoreEntity):
    """While on, nothing is written to the unit. On unless switched off."""

    _attr_entity_category = EntityCategory.CONFIG

    @property
    def available(self) -> bool:
        """It does not depend on the unit."""
        return True

    async def async_added_to_hass(self) -> None:
        """Take over the state from before the restart."""
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        self._set(last is None or last.state != STATE_OFF)

    @property
    def is_on(self) -> bool:
        """Return whether writing is blocked."""
        return self.coordinator.read_only

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Block writing."""
        self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Allow writing."""
        self._set(False)

    def _set(self, read_only: bool) -> None:
        self.coordinator.read_only = read_only
        self.coordinator.async_update_listeners()
