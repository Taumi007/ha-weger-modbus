"""Config flow."""

from __future__ import annotations

from typing import Any

from homeassistant.components.modbus import async_get_temporary_unit
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
)
from modbus_connection import ModbusError, ModbusExceptionError, ModbusTcpParams
import voluptuous as vol

from .const import (
    CONF_EFFICIENCY,
    CONF_INTERVAL,
    CONF_OIL_PRICE,
    CONF_UNIT_ID,
    CONF_ZONE_1,
    CONF_ZONE_2,
    DEFAULT_EFFICIENCY,
    DEFAULT_INTERVAL,
    DEFAULT_PORT,
    DEFAULT_UNIT_ID,
    DOMAIN,
)
from .coordinator import Identity, async_identify


def _number(
    minimum: float, maximum: float, unit: str | None = None, step: float = 1
) -> NumberSelector:
    config = NumberSelectorConfig(
        min=minimum, max=maximum, step=step, mode=NumberSelectorMode.BOX
    )
    if unit:
        config["unit_of_measurement"] = unit
    return NumberSelector(config)


CONNECTION: dict[Any, Any] = {
    vol.Required(CONF_HOST): TextSelector(),
    vol.Required(CONF_PORT, default=DEFAULT_PORT): _number(1, 65535),
    vol.Required(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): _number(1, 247),
}


def _zones(user_input: dict[str, Any]) -> dict[str, str]:
    """Take the names of the zones out of the input."""
    return {key: user_input.pop(key).strip() for key in (CONF_ZONE_1, CONF_ZONE_2)}


class WegerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up a ventilation unit."""

    async def _async_check(
        self, data: dict[str, Any]
    ) -> tuple[Identity | None, dict[str, str]]:
        """Ask the address who it is; also puts the input into shape."""
        data[CONF_HOST] = data[CONF_HOST].strip()
        data[CONF_PORT] = int(data[CONF_PORT])
        data[CONF_UNIT_ID] = int(data[CONF_UNIT_ID])
        params = ModbusTcpParams(host=data[CONF_HOST], port=data[CONF_PORT])
        try:
            async with async_get_temporary_unit(
                self.hass, params, data[CONF_UNIT_ID]
            ) as unit:
                identity = await async_identify(unit)
        except ModbusExceptionError:
            return None, {"base": "not_imperia"}
        except ModbusError, HomeAssistantError:
            return None, {"base": "cannot_connect"}
        return identity, {} if identity else {"base": "not_imperia"}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the address and the names of the zones."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(user_input)
            options = _zones(data)
            identity, errors = await self._async_check(data)
            if identity:
                await self.async_set_unique_id(identity.serial)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title="Weger Lüftung", data=data, options=options
                )
        schema = vol.Schema(
            {
                **CONNECTION,
                vol.Required(CONF_ZONE_1, default="Zone 1"): TextSelector(),
                vol.Required(CONF_ZONE_2, default="Zone 2"): TextSelector(),
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the address."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(user_input)
            identity, errors = await self._async_check(data)
            if identity:
                await self.async_set_unique_id(identity.serial)
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                return self.async_update_and_abort(
                    entry, data_updates=data, reason="reconfigure_successful"
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(CONNECTION), user_input or entry.data
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> WegerOptionsFlow:
        """Return the options flow."""
        return WegerOptionsFlow()


class WegerOptionsFlow(OptionsFlow):
    """Names of the zones, polling and the price of heating oil."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask for the options."""
        if user_input is not None:
            data = dict(user_input)
            zones = _zones(data)
            return self.async_create_entry(
                data={**data, **zones, CONF_INTERVAL: int(data[CONF_INTERVAL])}
            )
        schema = vol.Schema(
            {
                vol.Required(CONF_ZONE_1): TextSelector(),
                vol.Required(CONF_ZONE_2): TextSelector(),
                vol.Required(CONF_INTERVAL, default=DEFAULT_INTERVAL): _number(
                    10, 600, "s"
                ),
                vol.Optional(CONF_OIL_PRICE): _number(0.01, 10, "€/l", 0.001),
                vol.Optional(CONF_EFFICIENCY, default=DEFAULT_EFFICIENCY): _number(
                    50, 110, "%"
                ),
            }
        )
        return self.async_show_form(
            step_id="init",
            data_schema=self.add_suggested_values_to_schema(
                schema, self.config_entry.options
            ),
        )
