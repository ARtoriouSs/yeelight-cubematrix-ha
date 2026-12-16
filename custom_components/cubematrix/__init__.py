"""The Yeelight Cube Matrix integration"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from .connection import CubeConnection
from .const import (
    CONF_DIRECTION,
    CONF_MODULES,
    DEFAULT_DIRECTION,
    DEFAULT_MODULES,
    DOMAIN,
)
from .data import DATA_KEY, CubeMatrixData, CubeRuntime
from .layout import Layout, parse_modules
from .player import Player
from .protocol import LampError, get_props
from .services import async_setup_services
from .websocket import async_setup_websocket

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CARD_URL = f"/{DOMAIN}/cubematrix-card.js"
CARD_PATH = Path(__file__).parent / "frontend" / "cubematrix-card.js"

PLATFORMS: list[Platform] = [
    Platform.EVENT,
    Platform.LIGHT,
    Platform.SELECT,
    Platform.SENSOR,
]

type CubeMatrixConfigEntry = ConfigEntry[CubeRuntime]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    hass.data[DATA_KEY] = await CubeMatrixData.async_load(hass)
    async_setup_services(hass)
    async_setup_websocket(hass)
    await _async_register_card(hass)
    return True


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve the pixel card and load it on every dashboard, no resource to add by hand"""
    if hass.http is None:
        return
    await hass.http.async_register_static_paths(
        [StaticPathConfig(CARD_URL, str(CARD_PATH), cache_headers=True)]
    )
    if "frontend" not in hass.config.components:
        return
    # The version busts the browser cache after an update
    integration = await async_get_integration(hass, DOMAIN)
    add_extra_js_url(hass, f"{CARD_URL}?v={integration.version}")


async def async_setup_entry(hass: HomeAssistant, entry: CubeMatrixConfigEntry) -> bool:
    # Only check that the lamp answers. The light entity turns it on (and puts
    # it in direct mode) when its restored state is on, never this setup
    try:
        await get_props(entry.data[CONF_HOST], ["power"])
    except LampError as err:
        raise ConfigEntryNotReady(str(err)) from err
    # An old music_port option is left in the options and not used
    options = entry.options
    layout = Layout(
        modules=parse_modules(options.get(CONF_MODULES, DEFAULT_MODULES)),
        direction=options.get(CONF_DIRECTION, DEFAULT_DIRECTION),
    )
    connection = CubeConnection(entry.data[CONF_HOST])
    player = Player(connection, layout, hass.data[DATA_KEY].library)
    entry.runtime_data = CubeRuntime(connection=connection, player=player)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CubeMatrixConfigEntry) -> bool:
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    runtime = entry.runtime_data
    # The player goes first, so nothing uses the connection after it closes
    await runtime.player.shutdown()
    await runtime.connection.close()
    return True
