"""Config flow for Guardian Photos of the Day."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_API_KEY,
    CONF_MAX_PHOTOS,
    CONF_ROTATION_INTERVAL,
    CONF_ROTATION_ORDER,
    CONF_SCAN_INTERVAL,
    DEFAULT_MAX_PHOTOS,
    DEFAULT_ROTATION_INTERVAL,
    DEFAULT_ROTATION_ORDER,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    ROTATION_ORDER_RANDOM,
    ROTATION_ORDER_SEQUENTIAL,
)
from .guardian_api import GuardianAuthError, GuardianContentClient
from .guardian_api.exceptions import GuardianApiError

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_KEY): str,
    }
)


class GuardianPotdConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Guardian Photos of the Day."""

    VERSION = 1

    async def async_step_user(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass)
            client = GuardianContentClient(
                api_key=user_input[CONF_API_KEY],
                session=session,
            )

            try:
                await client.async_validate_api_key()
            except GuardianAuthError:
                errors["base"] = "invalid_auth"
            except GuardianApiError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                errors["base"] = "unknown"

            if not errors:
                return self.async_create_entry(
                    title="Guardian Photos of the Day",
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reauth(
        self,
        entry_data: dict[str, Any],
    ) -> ConfigFlowResult:
        """Handle reauthentication."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle reauthentication confirmation."""
        errors: dict[str, str] = {}

        if user_input is not None:
            session = async_get_clientsession(self.hass)
            client = GuardianContentClient(
                api_key=user_input[CONF_API_KEY],
                session=session,
            )

            try:
                await client.async_validate_api_key()
            except GuardianAuthError:
                errors["base"] = "invalid_auth"
            except GuardianApiError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                errors["base"] = "unknown"

            if not errors:
                return self.async_update_reload_and_abort(
                    self._get_reauth_entry(),
                    data_updates=user_input,
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_reconfigure(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Handle reconfiguration."""
        errors: dict[str, str] = {}

        if user_input is not None:
            session = async_get_clientsession(self.hass)
            client = GuardianContentClient(
                api_key=user_input[CONF_API_KEY],
                session=session,
            )

            try:
                await client.async_validate_api_key()
            except GuardianAuthError:
                errors["base"] = "invalid_auth"
            except GuardianApiError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                errors["base"] = "unknown"

            if not errors:
                return self.async_update_reload_and_abort(
                    self._get_reconfigure_entry(),
                    data_updates=user_input,
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> GuardianPotdOptionsFlow:
        """Return the options flow handler."""
        return GuardianPotdOptionsFlow(config_entry)


class GuardianPotdOptionsFlow(OptionsFlow):
    """Handle options for Guardian Photos of the Day."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self,
        user_input: dict[str, Any] | None = None,
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        scan_interval_default = self._config_entry.options.get(
            CONF_SCAN_INTERVAL,
            int(DEFAULT_SCAN_INTERVAL.total_seconds() / 60),
        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_SCAN_INTERVAL,
                        default=scan_interval_default,
                    ): vol.All(vol.Coerce(int), vol.Range(min=30, max=1440)),
                    vol.Optional(
                        CONF_MAX_PHOTOS,
                        default=self._config_entry.options.get(
                            CONF_MAX_PHOTOS, DEFAULT_MAX_PHOTOS
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=1, max=30)),
                    vol.Optional(
                        CONF_ROTATION_INTERVAL,
                        default=self._config_entry.options.get(
                            CONF_ROTATION_INTERVAL, DEFAULT_ROTATION_INTERVAL
                        ),
                    ): vol.All(vol.Coerce(int), vol.Range(min=5, max=3600)),
                    vol.Optional(
                        CONF_ROTATION_ORDER,
                        default=self._config_entry.options.get(
                            CONF_ROTATION_ORDER, DEFAULT_ROTATION_ORDER
                        ),
                    ): vol.In(
                        [ROTATION_ORDER_SEQUENTIAL, ROTATION_ORDER_RANDOM]
                    ),
                }
            ),
        )
