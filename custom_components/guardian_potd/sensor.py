"""Sensor platform for Guardian Photos of the Day."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CURRENT_PHOTO_INDEX, DOMAIN, SIGNAL_PHOTO_INDEX_CHANGED
from .coordinator import GuardianPotdCoordinator

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Guardian POTD sensor entities."""
    coordinator: GuardianPotdCoordinator = entry.runtime_data

    async_add_entities(
        [
            GuardianCurrentPhotoTitleSensor(coordinator, entry),
            GuardianCurrentPhotoDescriptionSensor(coordinator, entry),
            GuardianCurrentPhotoCreditSensor(coordinator, entry),
            GuardianGalleryTitleSensor(coordinator, entry),
            GuardianGalleryDateSensor(coordinator, entry),
            GuardianPhotoCountSensor(coordinator, entry),
        ]
    )


class GuardianBaseSensor(CoordinatorEntity[GuardianPotdCoordinator], SensorEntity):
    """Base sensor for Guardian POTD."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_device_info = _device_info(entry)

    async def async_added_to_hass(self) -> None:
        """Register dispatcher listener for photo index changes."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_PHOTO_INDEX_CHANGED, self._handle_photo_index_changed)
        )

    @callback
    def _handle_photo_index_changed(self) -> None:
        """Handle photo index change signal."""
        self.async_write_ha_state()


class GuardianCurrentPhotoTitleSensor(GuardianBaseSensor):
    """Sensor for the current rotating photo's title."""

    _attr_translation_key = "current_photo_title"
    _attr_name = "Current photo title"
    _attr_icon = "mdi:format-title"

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{DOMAIN}_current_photo_title"

    @property
    def native_value(self) -> str | None:
        """Return the current photo title."""
        if self.coordinator.data and self.coordinator.data.photos:
            idx = self.hass.data.get(DOMAIN, {}).get(CURRENT_PHOTO_INDEX, 0)
            idx = min(idx, len(self.coordinator.data.photos) - 1)
            value = self.coordinator.data.photos[idx].title
            if value and len(value) > 255:
                return value[:252] + "..."
            return value
        return None


class GuardianCurrentPhotoDescriptionSensor(GuardianBaseSensor):
    """Sensor for the current rotating photo's description."""

    _attr_translation_key = "current_photo_description"
    _attr_name = "Current photo description"
    _attr_icon = "mdi:text"

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{DOMAIN}_current_photo_description"

    @property
    def native_value(self) -> str | None:
        """Return the current photo description."""
        if self.coordinator.data and self.coordinator.data.photos:
            idx = self.hass.data.get(DOMAIN, {}).get(CURRENT_PHOTO_INDEX, 0)
            idx = min(idx, len(self.coordinator.data.photos) - 1)
            value = self.coordinator.data.photos[idx].description
            if value and len(value) > 255:
                return value[:252] + "..."
            return value
        return None


class GuardianCurrentPhotoCreditSensor(GuardianBaseSensor):
    """Sensor for the current rotating photo's credit."""

    _attr_translation_key = "current_photo_credit"
    _attr_name = "Current photo credit"
    _attr_icon = "mdi:camera"

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{DOMAIN}_current_photo_credit"

    @property
    def native_value(self) -> str | None:
        """Return the current photo credit."""
        if self.coordinator.data and self.coordinator.data.photos:
            idx = self.hass.data.get(DOMAIN, {}).get(CURRENT_PHOTO_INDEX, 0)
            idx = min(idx, len(self.coordinator.data.photos) - 1)
            return self.coordinator.data.photos[idx].credit
        return None


class GuardianGalleryTitleSensor(GuardianBaseSensor):
    """Sensor for the gallery title."""

    _attr_translation_key = "gallery_title"
    _attr_name = "Gallery title"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:newspaper-variant-outline"

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{DOMAIN}_gallery_title"

    @property
    def native_value(self) -> str | None:
        """Return the gallery title."""
        if self.coordinator.data:
            return self.coordinator.data.title
        return None


class GuardianGalleryDateSensor(GuardianBaseSensor):
    """Sensor for the gallery publication date."""

    _attr_translation_key = "gallery_date"
    _attr_name = "Gallery date"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{DOMAIN}_gallery_date"

    @property
    def native_value(self) -> Any:
        """Return the gallery publication date."""
        if self.coordinator.data:
            return self.coordinator.data.published
        return None


class GuardianPhotoCountSensor(GuardianBaseSensor):
    """Sensor for the number of photos in the gallery."""

    _attr_translation_key = "photo_count"
    _attr_name = "Photo count"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:counter"

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{DOMAIN}_photo_count"

    @property
    def native_value(self) -> int | None:
        """Return the number of photos."""
        if self.coordinator.data:
            return len(self.coordinator.data.photos)
        return None


def _device_info(entry: ConfigEntry) -> DeviceInfo:
    """Return device info."""
    return DeviceInfo(
        identifiers={(DOMAIN, DOMAIN)},
        name="Guardian Photos of the Day",
        manufacturer="The Guardian",
        model="Photos of the Day",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://www.theguardian.com/news/series/ten-best-photographs-of-the-day",
    )
