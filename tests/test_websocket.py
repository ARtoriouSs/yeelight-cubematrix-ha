from custom_components.cubematrix import CARD_URL
from custom_components.cubematrix.layout import Layout

from .conftest import settle

HOST = "10.0.0.1"
LIGHT = "light.cube_matrix_10_0_0_1"
SENSOR = "sensor.cube_matrix_10_0_0_1_playing"

CHECK = """
name: dot
size: 5x5
palette: {x: '#ff8000'}
frames:
  - |
    .....
    .....
    ..x..
    .....
    .....
"""


async def subscribe(client, entity_id):
    await client.send_json_auto_id({"type": "cubematrix/frames", "entity_id": entity_id})
    result = await client.receive_json()
    return result


async def test_frames_follow_the_cube(hass, add_cube, hass_ws_client):
    await add_cube(HOST)
    client = await hass_ws_client(hass)
    result = await subscribe(client, LIGHT)
    assert result["success"]
    first = (await client.receive_json())["event"]
    assert first["width"] == 5 and first["height"] == 5
    assert len(first["pixels"]) == 25 * 6
    assert first["spots"] == []

    await hass.services.async_call(
        "cubematrix", "show", {"entity_id": LIGHT, "definition": CHECK, "then": "hold"}, blocking=True
    )
    await settle(hass)
    event = None
    while event is None or event["pixels"][12 * 6 : 13 * 6] != "ff8000":
        event = (await client.receive_json())["event"]
    assert event["pixels"].count("000000") == 24

    await hass.services.async_call("light", "turn_off", {"entity_id": LIGHT}, blocking=True)
    await settle(hass)
    while event["pixels"] is not None:
        event = (await client.receive_json())["event"]
    assert event["spots"] is None


async def test_frames_by_any_cube_entity_with_spots(hass, add_cube, hass_ws_client):
    entry = await add_cube(HOST)
    hass.config_entries.async_update_entry(
        entry, options={"modules": "matrix, spot", "direction": "horizontal"}
    )
    await hass.config_entries.async_reload(entry.entry_id)
    await settle(hass)
    assert entry.runtime_data.player.layout == Layout(("matrix", "spot"))
    client = await hass_ws_client(hass)
    assert (await subscribe(client, SENSOR))["success"]
    event = (await client.receive_json())["event"]
    assert len(event["spots"]) == 1


async def test_unload_closes_frames(hass, add_cube, hass_ws_client):
    entry = await add_cube(HOST)
    client = await hass_ws_client(hass)
    assert (await subscribe(client, LIGHT))["success"]
    await client.receive_json()
    await hass.config_entries.async_unload(entry.entry_id)
    event = (await client.receive_json())["event"]
    while not event.get("closed"):
        event = (await client.receive_json())["event"]
    result = await subscribe(client, LIGHT)
    assert not result["success"]
    assert result["error"]["code"] == "not_found"


async def test_unknown_entity(hass, add_cube, hass_ws_client):
    await add_cube(HOST)
    client = await hass_ws_client(hass)
    result = await subscribe(client, "light.nope")
    assert result["error"]["code"] == "not_found"


async def test_card_is_served(hass, add_cube, hass_client):
    await add_cube(HOST)
    client = await hass_client()
    response = await client.get(CARD_URL)
    assert response.status == 200
    assert 'customElements.define("cubematrix-card"' in await response.text()
