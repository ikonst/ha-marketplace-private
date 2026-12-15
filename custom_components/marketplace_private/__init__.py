"""Inject a GitHub PAT and raw download auth into Home Assistant Marketplace."""

from __future__ import annotations

from typing import Any

from aiogithubapi import GitHubAPI
import probatio

from homeassistant.components.marketplace import base as marketplace_base
from homeassistant.components.marketplace.const import (
    CLIENT_NAME,
    DOMAIN as MARKETPLACE_DOMAIN,
)
from homeassistant.const import CONF_TOKEN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

DOMAIN = "marketplace_private"

CONFIG_SCHEMA = probatio.Schema(
    {
        DOMAIN: probatio.Schema(
            {
                probatio.Required(CONF_TOKEN): cv.string,
            }
        )
    },
    extra=probatio.ALLOW_EXTRA,
)

_PATCHED = False


class _AuthRawSession:
    """Wrap ClientSession to send GitHub auth for raw.githubusercontent.com."""

    def __init__(self, manager: marketplace_base.MarketplaceManager) -> None:
        self._manager = manager
        self._session = manager.session

    def get(self, url: str, *args: Any, **kwargs: Any) -> Any:
        if (
            (token := self._manager.configuration.token)
            and isinstance(url, str)
            and url.startswith("https://raw.githubusercontent.com/")
        ):
            headers = dict(kwargs.get("headers") or {})
            headers.setdefault("Authorization", f"Bearer {token}")
            kwargs["headers"] = headers
        return self._session.get(url, *args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._session, name)


def _apply(manager: marketplace_base.MarketplaceManager, token: str) -> None:
    if manager.configuration.profile.uses_github_account:
        manager.configuration.token = token
        raw_session = (
            manager.session._session
            if isinstance(manager.session, _AuthRawSession)
            else manager.session
        )
        manager.githubapi = GitHubAPI(
            token=token,
            session=raw_session,
            client_name=CLIENT_NAME,
            base_url=manager.configuration.profile.api,
        )
    if not isinstance(manager.session, _AuthRawSession):
        manager.session = _AuthRawSession(manager)  # type: ignore[assignment]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Patch Marketplace to use the configured PAT for API and raw downloads."""
    global _PATCHED
    token: str = config[DOMAIN][CONF_TOKEN]

    if not _PATCHED:
        _PATCHED = True
        orig_init = marketplace_base.MarketplaceManager.__init__

        def _patched_init(
            self: marketplace_base.MarketplaceManager, *args: Any, **kwargs: Any
        ) -> None:
            orig_init(self, *args, **kwargs)
            _apply(self, token)

        marketplace_base.MarketplaceManager.__init__ = _patched_init  # type: ignore[method-assign]

    for entry in hass.config_entries.async_loaded_entries(MARKETPLACE_DOMAIN):
        _apply(entry.runtime_data, token)

    return True
