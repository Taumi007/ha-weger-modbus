"""Constants."""

from __future__ import annotations

import logging

from homeassistant.const import Platform

DOMAIN = "weger_modbus"
LOGGER = logging.getLogger(__package__)
PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]

CONF_UNIT_ID = "unit_id"
CONF_INTERVAL = "interval"
CONF_ZONE_1 = "zone_1"
CONF_ZONE_2 = "zone_2"

DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
DEFAULT_INTERVAL = 30
