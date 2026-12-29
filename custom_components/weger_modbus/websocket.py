"""Websocket command of the panel."""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
import voluptuous as vol

from .catalog import POINTS, ZONES
from .const import CONF_EFFICIENCY, CONF_OIL_PRICE, DEFAULT_EFFICIENCY, DOMAIN
from .sensor import KINDS


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    """Register the command."""
    websocket_api.async_register_command(hass, ws_get)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/get"})
@callback
def ws_get(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Return the units: entity IDs by key, and all values.

    Some values have no enabled entity, so the panel needs them from here.
    """
    registry = er.async_get(hass)
    systems = []
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        coordinator = entry.runtime_data
        prefix = f"{coordinator.identity.serial}_"
        systems.append(
            {
                "entry_id": entry.entry_id,
                "title": entry.title,
                "available": coordinator.last_update_success,
                "read_only": coordinator.read_only,
                "version": coordinator.identity.version,
                "zones": {zone: entry.options[f"zone_{zone}"] for zone in ZONES},
                "oil_price": entry.options.get(CONF_OIL_PRICE),
                "efficiency": entry.options.get(CONF_EFFICIENCY, DEFAULT_EFFICIENCY),
                "entities": {
                    item.unique_id.removeprefix(prefix): item.entity_id
                    for item in er.async_entries_for_config_entry(
                        registry, entry.entry_id
                    )
                    if item.disabled_by is None
                },
                "values": coordinator.data,
                "units": {
                    key: KINDS[point.kind].native_unit_of_measurement
                    for key, point in POINTS.items()
                    if point.kind in KINDS
                },
            }
        )
    connection.send_result(msg["id"], {"systems": systems})
