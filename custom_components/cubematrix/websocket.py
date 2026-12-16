"""Live frames for the pixel card, over the Home Assistant websocket"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er

from .const import DOMAIN

if TYPE_CHECKING:
    from .artformat import RGB
    from .player import Player

FRAMES_COMMAND = f"{DOMAIN}/frames"


@callback
def async_setup_websocket(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_frames)


def _hex(colour: RGB) -> str:
    return "%02x%02x%02x" % colour


def frame_message(player: Player) -> dict[str, Any]:
    """What the card needs to draw the cube: pixels and spots as rrggbb, None while off"""
    layout = player.layout
    message: dict[str, Any] = {
        "width": layout.width,
        "height": layout.height,
        "pixels": None,
        "spots": None,
    }
    if player.closed:
        message["closed"] = True
        return message
    if player.frame is not None:
        frame, spots = player.frame
        message["pixels"] = "".join(_hex(colour) for colour in frame)
        message["spots"] = [_hex(colour) for colour in layout.spot_colours(frame, spots)]
    return message


def _player_for(hass: HomeAssistant, entity_id: str) -> Player | None:
    """The player of the cube that owns the entity, any entity of the cube works"""
    entity = er.async_get(hass).async_get(entity_id)
    if entity is None or entity.platform != DOMAIN or entity.config_entry_id is None:
        return None
    entry = hass.config_entries.async_get_entry(entity.config_entry_id)
    if entry is None or entry.state is not ConfigEntryState.LOADED:
        return None
    return entry.runtime_data.player


@websocket_api.websocket_command(
    {
        vol.Required("type"): FRAMES_COMMAND,
        vol.Required("entity_id"): cv.entity_id,
    }
)
@callback
def ws_frames(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """Send the frame on the cube now and every new one. A closed message means the
    entry was unloaded (for example a layout change), the card subscribes again"""
    player = _player_for(hass, msg["entity_id"])
    if player is None:
        connection.send_error(
            msg["id"], websocket_api.ERR_NOT_FOUND, f"{msg['entity_id']} is not a loaded cube"
        )
        return

    @callback
    def send() -> None:
        connection.send_message(websocket_api.event_message(msg["id"], frame_message(player)))

    connection.subscriptions[msg["id"]] = player.add_frame_listener(send)
    connection.send_result(msg["id"])
    send()
