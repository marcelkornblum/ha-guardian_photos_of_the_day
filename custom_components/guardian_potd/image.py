"""Image platform for Guardian Photos of the Day."""

from __future__ import annotations

import logging
import random
from datetime import UTC, datetime
from typing import Any

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_CREDIT,
    ATTR_DESCRIPTION,
    ATTR_GALLERY_TITLE,
    ATTR_GALLERY_URL,
    ATTR_PHOTO_COUNT,
    ATTR_PHOTO_INDEX,
    ATTR_SOURCE_HEIGHT,
    ATTR_SOURCE_WIDTH,
    ATTR_TITLE,
    CONF_MAX_PHOTOS,
    CONF_ROTATION_INTERVAL,
    CONF_ROTATION_ORDER,
    CURRENT_PHOTO_INDEX,
    DEFAULT_MAX_PHOTOS,
    DEFAULT_ROTATION_INTERVAL,
    DEFAULT_ROTATION_ORDER,
    DOMAIN,
    ROTATION_ORDER_RANDOM,
    SIGNAL_PHOTO_INDEX_CHANGED,
)
from .coordinator import GuardianPotdCoordinator

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Guardian POTD image entities."""
    coordinator: GuardianPotdCoordinator = entry.runtime_data

    max_photos = entry.options.get(CONF_MAX_PHOTOS, DEFAULT_MAX_PHOTOS)
    rotation_interval = entry.options.get(CONF_ROTATION_INTERVAL, DEFAULT_ROTATION_INTERVAL)
    rotation_order = entry.options.get(CONF_ROTATION_ORDER, DEFAULT_ROTATION_ORDER)

    entities: list[ImageEntity] = [
        GuardianCurrentPhotoEntity(
            coordinator,
            entry,
            rotation_interval,
            rotation_order,
        ),
    ]

    for idx in range(max_photos):
        entities.append(
            GuardianPhotoEntity(coordinator, entry, idx),
        )

    async_add_entities(entities)


class GuardianCurrentPhotoEntity(CoordinatorEntity[GuardianPotdCoordinator], ImageEntity):
    """Image entity that rotates through Guardian Photos of the Day."""

    _attr_has_entity_name = True
    _attr_translation_key = "current_photo"
    _attr_name = "Current photo"

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
        rotation_interval: int,
        rotation_order: str,
    ) -> None:
        """Initialize the rotating photo entity."""
        super().__init__(coordinator)
        ImageEntity.__init__(self, coordinator.hass)
        self._attr_unique_id = f"{DOMAIN}_current"
        self._attr_device_info = _device_info(entry)
        self._rotation_interval = rotation_interval
        self._rotation_order = rotation_order
        self._current_index = 0
        self._unsub_timer: callback | None = None
        self._entry = entry

    async def async_added_to_hass(self) -> None:
        """Start rotation timer and listen for next/previous events."""
        await super().async_added_to_hass()
        self._update_from_gallery()
        self._start_rotation_timer()

        self.async_on_remove(
            self.hass.bus.async_listen(
                f"{DOMAIN}_next_photo",
                self._handle_next_photo,
            )
        )
        self.async_on_remove(
            self.hass.bus.async_listen(
                f"{DOMAIN}_previous_photo",
                self._handle_previous_photo,
            )
        )

    def _start_rotation_timer(self) -> None:
        """Start the photo rotation timer."""
        if self._unsub_timer is not None:
            self._unsub_timer()  # type: ignore[misc]

        from datetime import timedelta

        self._unsub_timer = async_track_time_interval(
            self.hass,
            self._rotate_photo,
            timedelta(seconds=self._rotation_interval),
        )
        self.async_on_remove(self._unsub_timer)  # type: ignore[arg-type]

    @callback
    def _rotate_photo(self, _now: datetime | None = None) -> None:
        """Advance to the next photo."""
        if not self.coordinator.data or not self.coordinator.data.photos:
            return

        num_photos = len(self.coordinator.data.photos)

        if self._rotation_order == ROTATION_ORDER_RANDOM:
            self._current_index = random.randint(0, num_photos - 1)  # noqa: S311
        else:
            self._current_index = (self._current_index + 1) % num_photos

        self._update_from_gallery()
        self.async_write_ha_state()

    @callback
    def _handle_next_photo(self, event: Any) -> None:
        """Handle next_photo event."""
        if event.data.get("entry_id") != self._entry.entry_id:
            return
        if not self.coordinator.data or not self.coordinator.data.photos:
            return
        num_photos = len(self.coordinator.data.photos)
        self._current_index = (self._current_index + 1) % num_photos
        self._update_from_gallery()
        self.async_write_ha_state()

    @callback
    def _handle_previous_photo(self, event: Any) -> None:
        """Handle previous_photo event."""
        if event.data.get("entry_id") != self._entry.entry_id:
            return
        if not self.coordinator.data or not self.coordinator.data.photos:
            return
        num_photos = len(self.coordinator.data.photos)
        self._current_index = (self._current_index - 1) % num_photos
        self._update_from_gallery()
        self.async_write_ha_state()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        if self.coordinator.data and self.coordinator.data.photos:
            num_photos = len(self.coordinator.data.photos)
            if self._current_index >= num_photos:
                self._current_index = 0
        self._update_from_gallery()
        self.async_write_ha_state()

    @property
    def image_url(self) -> str | None:
        """Return URL of image (override cached_property for rotation)."""
        return self._attr_image_url

    @property
    def image_last_updated(self) -> datetime | None:
        """Return when the image was last updated (override cached_property for rotation)."""
        return self._attr_image_last_updated

    def _update_from_gallery(self) -> None:
        """Update internal state from the current gallery photo."""
        self.hass.data.setdefault(DOMAIN, {})[CURRENT_PHOTO_INDEX] = self._current_index

        if not self.coordinator.data or not self.coordinator.data.photos:
            self._attr_image_url = None
            self._attr_image_last_updated = None
            return

        photo = self.coordinator.data.photos[self._current_index]
        self._attr_image_url = photo.image_url

        self._attr_image_last_updated = datetime.now(tz=UTC)

        self._cached_image = None

        async_dispatcher_send(self.hass, SIGNAL_PHOTO_INDEX_CHANGED)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        if not self.coordinator.data or not self.coordinator.data.photos:
            return {}

        photo = self.coordinator.data.photos[self._current_index]
        gallery = self.coordinator.data
        return {
            ATTR_TITLE: photo.title,
            ATTR_DESCRIPTION: photo.description,
            ATTR_CREDIT: photo.credit,
            ATTR_PHOTO_INDEX: self._current_index + 1,
            ATTR_PHOTO_COUNT: len(gallery.photos),
            ATTR_GALLERY_TITLE: gallery.title,
            ATTR_GALLERY_URL: gallery.url,
            ATTR_SOURCE_WIDTH: photo.source_width,
            ATTR_SOURCE_HEIGHT: photo.source_height,
        }


class GuardianPhotoEntity(CoordinatorEntity[GuardianPotdCoordinator], ImageEntity):
    """Image entity for a specific Guardian Photo of the Day."""

    _attr_has_entity_name = True
    _attr_translation_key = "photo"
    _attr_entity_registry_enabled_default = False

    def __init__(
        self,
        coordinator: GuardianPotdCoordinator,
        entry: ConfigEntry,
        index: int,
    ) -> None:
        """Initialize the photo entity."""
        super().__init__(coordinator)
        ImageEntity.__init__(self, coordinator.hass)
        self._index = index
        self._attr_unique_id = f"{DOMAIN}_photo_{index}"
        self._attr_device_info = _device_info(entry)
        self._attr_translation_placeholders = {"number": str(index + 1)}
        self._attr_name = f"Photo {index + 1}"

    async def async_added_to_hass(self) -> None:
        """Set initial image state from coordinator data."""
        await super().async_added_to_hass()
        self._update_from_gallery()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self._update_from_gallery()
        self.async_write_ha_state()

    def _update_from_gallery(self) -> None:
        """Update internal state from the gallery."""
        if (
            not self.coordinator.data
            or not self.coordinator.data.photos
            or self._index >= len(self.coordinator.data.photos)
        ):
            self._attr_image_url = None
            self._attr_image_last_updated = None
            return

        photo = self.coordinator.data.photos[self._index]
        self._attr_image_url = photo.image_url
        self._attr_image_last_updated = self.coordinator.data.published

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        if not super().available:
            return False
        if not self.coordinator.data or not self.coordinator.data.photos:
            return False
        return self._index < len(self.coordinator.data.photos)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        if (
            not self.coordinator.data
            or not self.coordinator.data.photos
            or self._index >= len(self.coordinator.data.photos)
        ):
            return {}

        photo = self.coordinator.data.photos[self._index]
        gallery = self.coordinator.data
        return {
            ATTR_TITLE: photo.title,
            ATTR_DESCRIPTION: photo.description,
            ATTR_CREDIT: photo.credit,
            ATTR_GALLERY_TITLE: gallery.title,
            ATTR_GALLERY_URL: gallery.url,
            ATTR_SOURCE_WIDTH: photo.source_width,
            ATTR_SOURCE_HEIGHT: photo.source_height,
        }


def _device_info(entry: ConfigEntry) -> DeviceInfo:
    """Return device info for the Guardian POTD device."""
    return DeviceInfo(
        identifiers={(DOMAIN, DOMAIN)},
        name="Guardian Photos of the Day",
        manufacturer="The Guardian",
        model="Photos of the Day",
        entry_type=DeviceEntryType.SERVICE,
        configuration_url="https://www.theguardian.com/news/series/ten-best-photographs-of-the-day",
    )
