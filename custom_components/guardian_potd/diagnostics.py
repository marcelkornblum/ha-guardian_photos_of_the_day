"""Diagnostics support for Guardian Photos of the Day."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .coordinator import GuardianPotdCoordinator


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: ConfigEntry,
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator: GuardianPotdCoordinator = entry.runtime_data

    gallery_data: dict[str, Any] = {}
    if coordinator.data:
        gallery_data = {
            "gallery_id": coordinator.data.gallery_id,
            "title": coordinator.data.title,
            "url": coordinator.data.url,
            "published": coordinator.data.published.isoformat(),
            "photo_count": len(coordinator.data.photos),
            "photos": [
                {
                    "title": photo.title,
                    "description": (
                        photo.description[:100] + "..." if len(photo.description) > 100 else photo.description
                    ),
                    "credit": photo.credit,
                    "image_url": photo.image_url,
                    "source_width": photo.source_width,
                    "source_height": photo.source_height,
                }
                for photo in coordinator.data.photos
            ],
        }

    return {
        "config_entry": {
            "options": dict(entry.options),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "update_interval": str(coordinator.update_interval),
        },
        "gallery": gallery_data,
    }
