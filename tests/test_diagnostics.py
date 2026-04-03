"""Tests for Guardian POTD diagnostics."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from homeassistant.core import HomeAssistant

from custom_components.guardian_potd.const import CONF_API_KEY
from custom_components.guardian_potd.diagnostics import async_get_config_entry_diagnostics

from .conftest import MOCK_API_KEY, MOCK_GALLERY


async def test_diagnostics(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test diagnostics returns correct data and redacts API key."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.GuardianContentClient",
    ) as mock_cls:
        client = mock_cls.return_value
        client.async_get_latest_gallery = AsyncMock(return_value=MOCK_GALLERY)

        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        diag = await async_get_config_entry_diagnostics(hass, mock_config_entry)

        assert diag["config_entry"]["data"][CONF_API_KEY] == "**REDACTED**"
        assert diag["gallery"]["title"] == MOCK_GALLERY.title
        assert diag["gallery"]["photo_count"] == len(MOCK_GALLERY.photos)
        assert diag["coordinator"]["last_update_success"] is True
