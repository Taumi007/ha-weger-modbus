"""Weger ventilation units with an Imperia 51 control, over Modbus TCP.

The connection belongs to Home Assistant's ``modbus`` integration, which
shares it between all integrations that talk to the same device.
"""

from __future__ import annotations

from homeassistant.components.modbus import async_get_unit
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    entity_registry as er,
)
from homeassistant.helpers.typing import ConfigType
from modbus_connection import ModbusTcpParams

from .catalog import POINTS
from .const import CONF_UNIT_ID, DOMAIN, PLATFORMS
from .coordinator import TIMEOUT, WegerConfigEntry, WegerCoordinator
from .entity import device_info
from .panel import async_register_panel, async_unregister_panel
from .websocket import async_setup_websocket

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the panel's websocket command."""
    async_setup_websocket(hass)
    return True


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
    # Up to 0.1.0-beta.1 the settings were sensors.
    registry = er.async_get(hass)
    for key, point in POINTS.items():
        unique_id = f"{coordinator.identity.serial}_{key}"
        old = registry.async_get_entity_id("sensor", DOMAIN, unique_id)
        if point.writable and old:
            registry.async_remove(old)
    # Up to 0.1.0-beta.2 the extract fan of zone 1 was not proven.
    for platform, key in (
        ("binary_sensor", "extract_fan_zone_1"),
        ("sensor", "extract_fan_speed_zone_1"),
    ):
        entity_id = registry.async_get_entity_id(
            platform, DOMAIN, f"{coordinator.identity.serial}_{key}"
        )
        if entity_id and (
            registry.async_get(entity_id).disabled_by
            is er.RegistryEntryDisabler.INTEGRATION
        ):
            registry.async_update_entity(entity_id, disabled_by=None)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    await async_register_panel(hass)
    return True


async def _async_reload(hass: HomeAssistant, entry: WegerConfigEntry) -> None:
    """Set up again after a change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: WegerConfigEntry) -> bool:
    """Unload a ventilation unit."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    if len(hass.config_entries.async_loaded_entries(DOMAIN)) <= 1:
        async_unregister_panel(hass)
    return True
