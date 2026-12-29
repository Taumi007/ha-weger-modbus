"""Base entity."""

from __future__ import annotations

from typing import Any

from homeassistant.const import EntityCategory
from homeassistant.helpers.device_registry import ChildDeviceInfo, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .catalog import Point
from .const import CONF_ZONE_1, CONF_ZONE_2, DOMAIN
from .coordinator import WegerCoordinator


def zone_names(coordinator: WegerCoordinator) -> dict[str, str]:
    """Return the names of the zones as placeholders."""
    options = coordinator.config_entry.options
    return {key: options[key] for key in (CONF_ZONE_1, CONF_ZONE_2)}


def zone_info(coordinator: WegerCoordinator, zone: int) -> ChildDeviceInfo:
    """Describe a zone, a part of the unit."""
    assert coordinator.device_id
    return ChildDeviceInfo(
        identifiers={(DOMAIN, f"{coordinator.identity.serial}_zone_{zone}")},
        name=zone_names(coordinator)[f"zone_{zone}"],
        parent_device_id=coordinator.device_id,
    )


def device_info(coordinator: WegerCoordinator) -> DeviceInfo:
    """Describe the unit."""
    serial = coordinator.identity.serial
    return DeviceInfo(
        identifiers={(DOMAIN, serial)},
        name=coordinator.config_entry.title,
        manufacturer="Weger",
        model="Imperia 51",
        model_id=coordinator.identity.project or None,
        serial_number=serial,
        sw_version=coordinator.identity.version,
    )


class WegerEntity(CoordinatorEntity[WegerCoordinator]):
    """An entity that shows one value."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: WegerCoordinator,
        key: str,
        point: Point | None = None,
        zone: int | None = None,
    ) -> None:
        """Initialize; a calculated value has no point but may have a zone."""
        zone = point.zone if point else zone
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{coordinator.identity.serial}_{key}"
        self._attr_translation_key = key.removeprefix(f"zone_{zone}_")
        self._attr_device_info = (
            zone_info(coordinator, zone) if zone else device_info(coordinator)
        )
        if point is None:
            return
        self._attr_entity_registry_enabled_default = point.enabled
        if point.diagnostic:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC
        for suffix, name in zone_names(coordinator).items():
            if point.zone is None and key.endswith(suffix):
                self._attr_translation_key = key.removesuffix(f"_{suffix}") + "_of"
                self._attr_translation_placeholders = {"zone": name}

    @property
    def value(self) -> Any:
        """Return the current value."""
        return self.coordinator.data[self.key]
