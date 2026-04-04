"""The Guardian Photos of the Day integration."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    PLATFORMS,
)
from .coordinator import GuardianPotdCoordinator
from .guardian_api import GuardianContentClient

_LOGGER = logging.getLogger(__name__)

type GuardianPotdConfigEntry = ConfigEntry[GuardianPotdCoordinator]


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up Guardian Photos of the Day from configuration.yaml."""

    async def handle_refresh(call: ServiceCall) -> None:
        """Handle the refresh service call."""
        entries = hass.config_entries.async_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_config_entry",
            )
        for entry in entries:
            coordinator: GuardianPotdCoordinator = entry.runtime_data
            await coordinator.async_request_refresh()

    async def handle_next_photo(call: ServiceCall) -> None:
        """Handle the next_photo service call."""
        entries = hass.config_entries.async_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_config_entry",
            )
        for entry in entries:
            coordinator: GuardianPotdCoordinator = entry.runtime_data
            hass.bus.async_fire(f"{DOMAIN}_next_photo", {"entry_id": entry.entry_id})
            _LOGGER.debug("Fired next_photo event for %s", coordinator.name)

    async def handle_previous_photo(call: ServiceCall) -> None:
        """Handle the previous_photo service call."""
        entries = hass.config_entries.async_entries(DOMAIN)
        if not entries:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="no_config_entry",
            )
        for entry in entries:
            coordinator: GuardianPotdCoordinator = entry.runtime_data
            hass.bus.async_fire(f"{DOMAIN}_previous_photo", {"entry_id": entry.entry_id})
            _LOGGER.debug("Fired previous_photo event for %s", coordinator.name)

    hass.services.async_register(DOMAIN, "refresh", handle_refresh)
    hass.services.async_register(DOMAIN, "next_photo", handle_next_photo)
    hass.services.async_register(DOMAIN, "previous_photo", handle_previous_photo)

    return True


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Migrate old config entries to new version."""
    if config_entry.version == 1:
        hass.config_entries.async_update_entry(config_entry, data={}, version=2)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: GuardianPotdConfigEntry) -> bool:
    """Set up Guardian Photos of the Day from a config entry."""
    session = async_get_clientsession(hass)
    client = GuardianContentClient(session=session)

    scan_interval_minutes = entry.options.get(CONF_SCAN_INTERVAL, int(DEFAULT_SCAN_INTERVAL.total_seconds() / 60))
    scan_interval = timedelta(minutes=scan_interval_minutes)

    coordinator = GuardianPotdCoordinator(
        hass=hass,
        config_entry=entry,
        client=client,
        update_interval=scan_interval,
    )

    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    return True


async def _async_update_listener(hass: HomeAssistant, entry: GuardianPotdConfigEntry) -> None:
    """Handle options update."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: GuardianPotdConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
