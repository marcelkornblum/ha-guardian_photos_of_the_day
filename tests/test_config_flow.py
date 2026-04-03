"""Tests for the Guardian POTD config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.guardian_potd.const import CONF_API_KEY, DOMAIN
from custom_components.guardian_potd.guardian_api.exceptions import (
    GuardianApiError,
    GuardianAuthError,
)

from .conftest import MOCK_API_KEY


@pytest.fixture(autouse=True)
def _mock_setup_entry(mock_setup_entry: AsyncMock) -> None:
    """Automatically mock setup entry for all config flow tests."""


async def test_user_flow_success(hass: HomeAssistant) -> None:
    """Test a successful user config flow."""
    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(return_value=True)

        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "user"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: MOCK_API_KEY},
        )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "Guardian Photos of the Day"
        assert result["data"] == {CONF_API_KEY: MOCK_API_KEY}


async def test_user_flow_invalid_auth(hass: HomeAssistant) -> None:
    """Test user flow with invalid API key."""
    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(side_effect=GuardianAuthError("Invalid API key"))

        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: "bad-key"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_cannot_connect(hass: HomeAssistant) -> None:
    """Test user flow when API is unreachable."""
    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(side_effect=GuardianApiError("Connection error"))

        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: MOCK_API_KEY},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_user_flow_unknown_error(hass: HomeAssistant) -> None:
    """Test user flow with unexpected error."""
    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(side_effect=RuntimeError("Unexpected"))

        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: MOCK_API_KEY},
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


async def test_reauth_flow_success(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reauthentication flow."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(return_value=True)

        result = await mock_config_entry.start_reauth_flow(hass)
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "reauth_confirm"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: "new-api-key"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "reauth_successful"
        assert mock_config_entry.data[CONF_API_KEY] == "new-api-key"


async def test_reauth_flow_invalid_auth(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reauthentication flow with invalid key."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(side_effect=GuardianAuthError("Invalid"))

        result = await mock_config_entry.start_reauth_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: "bad-key"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}


async def test_reconfigure_flow_success(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reconfigure flow."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(return_value=True)

        result = await mock_config_entry.start_reconfigure_flow(hass)
        assert result["type"] is FlowResultType.FORM
        assert result["step_id"] == "reconfigure"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: "reconfigured-key"},
        )
        assert result["type"] is FlowResultType.ABORT
        assert result["reason"] == "reconfigure_successful"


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


async def test_reconfigure_flow_invalid_auth(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reconfigure flow with invalid API key."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(
            side_effect=GuardianAuthError("Invalid"),
        )

        result = await mock_config_entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: "bad-key"},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}


async def test_reconfigure_flow_cannot_connect(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reconfigure flow when API unreachable."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(
            side_effect=GuardianApiError("Connection"),
        )

        result = await mock_config_entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: MOCK_API_KEY},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_reconfigure_flow_unknown_error(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reconfigure flow with unknown error."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(
            side_effect=RuntimeError("Unexpected"),
        )

        result = await mock_config_entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: MOCK_API_KEY},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "unknown"}


async def test_reauth_flow_cannot_connect(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reauth flow when API unreachable."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(
            side_effect=GuardianApiError("Connection"),
        )

        result = await mock_config_entry.start_reauth_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: MOCK_API_KEY},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth_flow_unknown_error(
    hass: HomeAssistant,
    mock_config_entry,
) -> None:
    """Test reauth flow with unknown error."""
    mock_config_entry.add_to_hass(hass)

    with patch(
        "custom_components.guardian_potd.config_flow.GuardianContentClient",
    ) as mock_cls:
        mock_cls.return_value.async_validate_api_key = AsyncMock(
            side_effect=RuntimeError("Unexpected"),
        )

        result = await mock_config_entry.start_reauth_flow(hass)
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_API_KEY: MOCK_API_KEY},
        )
        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "unknown"}
