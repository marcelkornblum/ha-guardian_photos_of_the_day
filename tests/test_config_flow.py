"""Tests for the Guardian POTD config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.guardian_potd.const import DOMAIN
from custom_components.guardian_potd.guardian_api.exceptions import (
    GuardianApiError,
)


@pytest.fixture(autouse=True)
def _mock_setup_entry(mock_setup_entry: AsyncMock) -> None:
    """Automatically mock setup entry for all config flow tests."""


async def test_user_flow_success(hass: HomeAssistant) -> None:
    """Test a successful user config flow."""
    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_connection = AsyncMock(return_value=True)

        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "Guardian Photos of the Day"
        assert result["data"] == {}


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    """Test user flow when Guardian is unreachable."""
    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_connection = AsyncMock(
            side_effect=GuardianApiError("Connection error"),
        )

        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_unknown_error(hass: HomeAssistant) -> None:
    """Test user flow with unexpected error."""
    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_connection = AsyncMock(side_effect=RuntimeError("Unexpected"))

        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "unknown"}


async def test_user_flow_already_configured(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test user flow when already configured."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "single_instance_allowed"


async def test_options_flow(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test options flow."""
    mock_config_entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(mock_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        user_input={
            "scan_interval": 60,
            "max_photos": 10,
            "rotation_interval": 15,
            "rotation_order": "random",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"]["scan_interval"] == 60
    assert result["data"]["max_photos"] == 10
    assert result["data"]["rotation_interval"] == 15
    assert result["data"]["rotation_order"] == "random"
