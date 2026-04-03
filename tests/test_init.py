"""Tests for Guardian POTD integration setup and coordinator."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.guardian_potd.const import DOMAIN
from custom_components.guardian_potd.guardian_api.exceptions import (
    GuardianApiError,
    GuardianAuthError,
    GuardianRateLimitError,
)

from .conftest import MOCK_GALLERY


async def test_setup_entry(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test successful setup of config entry."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        assert mock_config_entry.state is ConfigEntryState.LOADED
        assert mock_config_entry.runtime_data is not None


async def test_setup_entry_auth_failure(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test setup failure due to auth error."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(side_effect=GuardianAuthError("Invalid API key"))

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR


async def test_setup_entry_api_failure(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test setup failure due to API error."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(side_effect=GuardianApiError("Connection error"))

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        assert mock_config_entry.state is ConfigEntryState.SETUP_RETRY


async def test_unload_entry(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test unloading a config entry."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()
        assert mock_config_entry.state is ConfigEntryState.LOADED

        await hass.config_entries.async_unload(mock_config_entry.entry_id)
        await hass.async_block_till_done()
        assert mock_config_entry.state is ConfigEntryState.NOT_LOADED


async def test_coordinator_update_success(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test coordinator successful data update."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        coordinator = mock_config_entry.runtime_data
        assert coordinator.data == MOCK_GALLERY
        assert coordinator.last_update_success is True


async def test_coordinator_rate_limited(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test coordinator handles rate limiting."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        # First call succeeds, second fails
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        # Now make it fail
        client.async_get_latest_gallery = AsyncMock(side_effect=GuardianRateLimitError("Rate limited"))
        coordinator = mock_config_entry.runtime_data
        await coordinator.async_refresh()

        assert coordinator.last_update_success is False


async def test_service_refresh_no_entries(hass: HomeAssistant) -> None:
    """Test refresh service raises when no entries configured."""
    from homeassistant.exceptions import ServiceValidationError

    # Set up the integration services via async_setup
    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "refresh", blocking=True)


async def test_service_next_photo_no_entries(hass: HomeAssistant) -> None:
    """Test next_photo service raises when no entries configured."""
    from homeassistant.exceptions import ServiceValidationError

    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "next_photo", blocking=True)


async def test_service_previous_photo_no_entries(hass: HomeAssistant) -> None:
    """Test previous_photo service raises when no entries configured."""
    from homeassistant.exceptions import ServiceValidationError

    assert await async_setup_component(hass, DOMAIN, {})
    await hass.async_block_till_done()

    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "previous_photo", blocking=True)


async def test_options_update_reloads_entry(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test that updating options triggers a reload."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        assert mock_config_entry.state is ConfigEntryState.LOADED

        # Update options to trigger reload
        hass.config_entries.async_update_entry(
            mock_config_entry,
            options={"rotation_interval": 60},
        )
        await hass.async_block_till_done()

        # Entry should still be loaded after reload
        assert mock_config_entry.state is ConfigEntryState.LOADED
