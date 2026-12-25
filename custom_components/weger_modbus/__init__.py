"""Weger ventilation units with an Imperia 51 control, over Modbus TCP.

The connection belongs to Home Assistant's ``modbus`` integration, which
shares it between all integrations that talk to the same device.
"""

from __future__ import annotations

from homeassistant.components.modbus import async_get_unit
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import device_registry as dr
from modbus_connection import ModbusTcpParams

from .const import CONF_UNIT_ID, PLATFORMS
from .coordinator import TIMEOUT, WegerConfigEntry, WegerCoordinator
from .entity import device_info


async def async_setup_entry(hass: HomeAssistant, entry: WegerConfigEntry) -> bool:
    """Set up a ventilation unit."""
    try:
        unit = async_get_unit(
            hass,
            entry,
            ModbusTcpParams(host=entry.data[CONF_HOST], port=entry.data[CONF_PORT]),
            entry.data[CONF_UNIT_ID],
        )
    except HomeAssistantError as err:
        raise ConfigEntryNotReady(str(err)) from err
    unit.require_timeout(TIMEOUT)
    coordinator = WegerCoordinator(hass, entry, unit)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    # The zones refer to the unit, so it has to exist first.
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, **device_info(coordinator).as_dict()
    )
    coordinator.device_id = device.id
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


async def _async_reload(hass: HomeAssistant, entry: WegerConfigEntry) -> None:
    """Set up again after a change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: WegerConfigEntry) -> bool:
    """Unload a ventilation unit."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
