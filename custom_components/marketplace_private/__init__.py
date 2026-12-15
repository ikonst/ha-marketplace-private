"""Inject a UI-configured GitHub PAT and raw download auth into Home Assistant Marketplace."""

from __future__ import annotations

from typing import Any

from aiogithubapi import GitHubAPI

from homeassistant.components.marketplace import base as marketplace_base
from homeassistant.components.marketplace.const import (
    CLIENT_NAME,
    DOMAIN as MARKETPLACE_DOMAIN,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN
from homeassistant.core import CoreState, HomeAssistant
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_PATCHED = False
_ACTIVE_TOKEN: str | None = None


class _AuthRawSession:
    """Wrap ClientSession to send GitHub auth for raw.githubusercontent.com."""

    def __init__(self, manager: marketplace_base.MarketplaceManager) -> None:
        self._manager = manager
        self._session = manager.session

    def get(self, url: str, *args: Any, **kwargs: Any) -> Any:
        if (
            _ACTIVE_TOKEN
            and (token := self._manager.configuration.token)
            and isinstance(url, str)
            and url.startswith("https://raw.githubusercontent.com/")
        ):
            headers = dict(kwargs.get("headers") or {})
            headers.setdefault("Authorization", f"Bearer {token}")
            kwargs["headers"] = headers
        return self._session.get(url, *args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._session, name)


def _apply(manager: marketplace_base.MarketplaceManager) -> None:
    if not _ACTIVE_TOKEN:
        return

    if manager.configuration.profile.uses_github_account:
        manager.configuration.token = _ACTIVE_TOKEN
        raw_session = (
            manager.session._session
            if isinstance(manager.session, _AuthRawSession)
            else manager.session
        )
        manager.githubapi = GitHubAPI(
            token=_ACTIVE_TOKEN,
            session=raw_session,
            client_name=CLIENT_NAME,
            base_url=manager.configuration.profile.api,
        )

    if not isinstance(manager.session, _AuthRawSession):
        manager.session = _AuthRawSession(manager)  # type: ignore[assignment]


def _install_hook() -> None:
    global _PATCHED
    if _PATCHED:
        return
    _PATCHED = True

    orig_init = marketplace_base.MarketplaceManager.__init__

    def _patched_init(
        self: marketplace_base.MarketplaceManager, *args: Any, **kwargs: Any
    ) -> None:
        orig_init(self, *args, **kwargs)
        _apply(self)

    marketplace_base.MarketplaceManager.__init__ = _patched_init  # type: ignore[method-assign]


def _schedule_marketplace_reload(hass: HomeAssistant) -> None:
    for entry in hass.config_entries.async_entries(MARKETPLACE_DOMAIN):
        if entry.disabled_by is None:
            hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Apply the configured PAT to Marketplace."""
    global _ACTIVE_TOKEN
    _ACTIVE_TOKEN = entry.data[CONF_TOKEN]
    _install_hook()

    if hass.state is CoreState.running:
        _schedule_marketplace_reload(hass)
    else:
        for mp_entry in hass.config_entries.async_loaded_entries(MARKETPLACE_DOMAIN):
            _apply(mp_entry.runtime_data)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove the PAT override and reload Marketplace if running."""
    global _ACTIVE_TOKEN
    _ACTIVE_TOKEN = None

    if hass.state is CoreState.running:
        _schedule_marketplace_reload(hass)

    return True
