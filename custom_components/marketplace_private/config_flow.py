"""Config flow for Marketplace Private Repos."""

from __future__ import annotations

from typing import Any

from aiogithubapi import GitHubAPI, GitHubAuthenticationException, GitHubException
import probatio

from homeassistant.components.marketplace.const import CLIENT_NAME
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import aiohttp_client
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import DOMAIN

GITHUB_PAT_URL = (
    "https://github.com/settings/personal-access-tokens/new"
    "?name=Home+Assistant+Marketplace"
    "&contents=read"
    "&metadata=read"
)

TOKEN_SCHEMA = probatio.Schema(
    {
        probatio.Required(CONF_TOKEN): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        )
    }
)


async def _async_validate_token(hass: HomeAssistant, token: str) -> str | None:
    """Validate the GitHub PAT via /rate_limit, returning an error key or None."""
    if not token:
        return "invalid_auth"

    api = GitHubAPI(
        token=token,
        session=aiohttp_client.async_get_clientsession(hass),
        client_name=CLIENT_NAME,
    )
    try:
        await api.rate_limit()
    except GitHubAuthenticationException:
        return "invalid_auth"
    except GitHubException:
        return "cannot_connect"
    return None


class MarketplacePrivateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config and reconfigure flow for Marketplace Private Repos."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle initial setup via the UI."""
        errors: dict[str, str] = {}

        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            if error := await _async_validate_token(self.hass, token):
                errors["base"] = error
            else:
                return self.async_create_entry(
                    title="Marketplace Private Repos",
                    data={CONF_TOKEN: token},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=TOKEN_SCHEMA,
            errors=errors,
            description_placeholders={"pat_url": GITHUB_PAT_URL},
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle rotating/updating the PAT at runtime via the UI."""
        errors: dict[str, str] = {}

        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            if error := await _async_validate_token(self.hass, token):
                errors["base"] = error
            else:
                return self.async_update_reload_and_abort(
                    self._get_reconfigure_entry(),
                    data_updates={CONF_TOKEN: token},
                )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=TOKEN_SCHEMA,
            errors=errors,
            description_placeholders={"pat_url": GITHUB_PAT_URL},
        )
