"""Constants."""

from __future__ import annotations

import logging

from homeassistant.const import Platform

DOMAIN = "weger_modbus"
LOGGER = logging.getLogger(__package__)
PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]

CONF_UNIT_ID = "unit_id"
CONF_INTERVAL = "interval"
CONF_OIL_PRICE = "oil_price"
CONF_EFFICIENCY = "efficiency"
CONF_ZONE_1 = "zone_1"
CONF_ZONE_2 = "zone_2"

DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
DEFAULT_INTERVAL = 30
DEFAULT_EFFICIENCY = 90

PANEL_URL_PATH = "weger-modbus"
PANEL_COMPONENT = "weger-modbus-panel"
PANEL_STATIC_URL = f"/{DOMAIN}_static"
