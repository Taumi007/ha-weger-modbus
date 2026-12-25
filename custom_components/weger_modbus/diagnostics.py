"""Diagnostics."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from .catalog import POINTS
from .coordinator import WegerConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: WegerConfigEntry
) -> dict[str, Any]:
    """Return every register with its raw word."""
    coordinator = entry.runtime_data
    return {
        "data": async_redact_data(entry.data, {CONF_HOST}),
        "options": dict(entry.options),
        "version": coordinator.identity.version,
        "registers": {
            key: {
                "table": point.table,
                "address": point.address,
                "word": coordinator.words.get(key),
                "value": coordinator.data[key],
            }
            for key, point in POINTS.items()
        },
        "airflow_setpoint": coordinator.data["airflow_setpoint"],
        "airflow_problem": coordinator.data["airflow_problem"],
    }
