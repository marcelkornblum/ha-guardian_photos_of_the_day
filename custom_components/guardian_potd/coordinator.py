"""Data update coordinator for Guardian Photos of the Day."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import TYPE_CHECKING

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .guardian_api import Gallery, GuardianAuthError, GuardianContentClient, GuardianRateLimitError

if TYPE_CHECKING:
    pass

_LOGGER = logging.getLogger(__name__)


class GuardianPotdCoordinator(DataUpdateCoordinator[Gallery]):
    """Coordinator to fetch Guardian Photos of the Day."""

    config_entry: ConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        client: GuardianContentClient,
        update_interval: timedelta,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name="Guardian Photos of the Day",
            config_entry=config_entry,
            update_interval=update_interval,
            always_update=False,
        )
        self.client = client

    async def _async_update_data(self) -> Gallery:
        """Fetch the latest gallery from the Guardian API."""
        try:
            return await self.client.async_get_latest_gallery()
        except GuardianAuthError as err:
            raise ConfigEntryAuthFailed(
                translation_domain="guardian_potd",
                translation_key="auth_failed",
            ) from err
        except GuardianRateLimitError as err:
            raise UpdateFailed(
                translation_key="rate_limited",
            ) from err
        except Exception as err:
            raise UpdateFailed(f"Error fetching Guardian gallery: {err}") from err
