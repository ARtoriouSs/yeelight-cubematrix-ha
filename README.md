# Yeelight Cube Matrix for Home Assistant

Play pixel art and animations on a Yeelight Cube Matrix lamp. The integration talks to the lamp over your local network. There is no cloud.

<a href="https://www.youtube.com/shorts/J9wLgRymfHQ"><img src="https://img.youtube.com/vi/J9wLgRymfHQ/oardefault.jpg" alt="Demo video: frogs and event animations on the cube" width="240"></a>

[Watch the demo on YouTube](https://www.youtube.com/shorts/J9wLgRymfHQ)

You get:

- a **light** (on/off and brightness),
- a **select** called Background (what the cube shows when nothing else plays),
- a **sensor** called Playing (the name of what is on the cube now),
- an **event** called Button (fires `tap` when you tap the lamp's button),
- actions to play pixel art, animations and generated effects,
- a **dashboard card** that shows every pixel of the cube live.

## Supported hardware

The integration only adds lamps that report the model `cubematrix`. Other Yeelight lamps are refused.

### Tested

| Device | Notes |
| --- | --- |
| Yeelight Cube Matrix base (YLFWD-0010) with one 5x5 matrix module | Everything in this README was tested on this setup: UDP frames up to 40 fps, the button, wake shows |

### Should work, not tested yet

| Device | Why it should work | What could be wrong |
| --- | --- | --- |
| Several 5x5 matrix modules on one base, in a row or in a column | They form one canvas (two matrices in a row are 10x5). Set the chain in the options | The order of the modules in the chain is a guess (the first one is the leftmost, or the bottom one in a column). If a picture comes out in the wrong order, please open an issue |
| 1x1 spot modules on the same base | Each one takes 5 LED slots in the chain (community notes, YeelightMatrix issue #11); it shows a colour from the art or the average colour of the picture | Not seen on a real lamp yet |
| Up to about 6 matrix modules | A frame for 6 matrices still fits in one UDP message | More modules don't fit in one message, so frames go over the slower LAN fallback (about 1 frame per second) |
| Several cubes in one Home Assistant | Each cube is its own entry with its own connection, tested with fake lamps | Only one real cube was tried |

### Not supported

| Device | Why |
| --- | --- |
| Yeelight Cube Lite (model `cubelite`) | Another model with a 20x5 panel; the setup refuses it. Use [Yeelight Cube](https://github.com/Max-src/yeelight-cube-ha) instead |
| Other Cube modules (for example light panels) | Their LED layout is unknown, so the canvas can't be drawn on them |
| Other Yeelight lamps | No per-LED control |

Tested with Home Assistant 2026.10 (Python 3.14).

## Other integrations for the Cube Matrix

The [Yeelight Cube](https://github.com/Max-src/yeelight-cube-ha) integration in HACS supports the Cube Matrix too. It drives the lamp over LAN music mode, and with Matter it can run the lamp's own effects, clock and drawings. It also supports Panel modules and has many Lovelace cards.

This integration is smaller and is made for playing pixel art from automations. What it does differently:

| | This integration | Yeelight Cube |
| --- | --- | --- |
| Frames | A UDP session in direct mode, up to 25 frames per second | Music mode, at most about 6 frames per second shown |
| Module layout | `matrix` and `spot` modules in a row or a column form one canvas, set in the options | Matrix, Panel and Spot modules, set in its Preview card |
| Pixel art | Presets in a YAML [pixel art format](#pixel-art-format): text frames with a palette, per-frame duration, files in your config folder or saved in the options | Drawings, text and effects from its cards and services |
| Button | A `tap` event on the Button entity for every short tap | No button events on the Cube Matrix |
| Matter | Not used | Optional, needed for the lamp's own effects and clock |

Use one of them for a lamp, not both: each one takes over the lamp, and the other one's picture is lost.

## Before you install

### Turn on LAN Control

In the Yeelight app, open the lamp, go to its settings and turn on **LAN Control**. Without it the lamp does not answer on the network.

### Reserve the lamp IP in your router

The integration finds the lamp by its IP address. Give each lamp a fixed address:

1. Find the lamp's MAC address in your router's device list.
2. In the router's DHCP settings, add a reservation (static lease) for that MAC and the IP you want.
3. Restart the lamp, or wait until it renews its lease.

This way the lamp keeps the same address after a restart of the lamp or the router.

## Installation

### HACS

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=ARtoriouSs&repository=yeelight-cubematrix-ha&category=integration)

1. Open **HACS** and search for **Yeelight Cube Matrix**.
2. Open it, choose **Download** and confirm.
3. Restart Home Assistant.

### HACS (custom repository)

If the search doesn't find it, add the repository by hand:

1. In HACS, open the menu, choose **Custom repositories**.
2. Add `https://github.com/ARtoriouSs/yeelight-cubematrix-ha`, category **Integration**.
3. Install **Yeelight Cube Matrix** and restart Home Assistant.

### Manual

1. Copy the folder `custom_components/cubematrix` into the `custom_components` folder of your Home Assistant config folder.
2. Restart Home Assistant.

## Setup

1. Go to **Settings > Devices & services > Add integration** and pick **Yeelight Cube Matrix**.
2. Enter the lamp's IP address.

The integration checks that the lamp answers and that it is a Cube Matrix. A lamp can be added only once.

### Options

Open the integration and choose **Configure**.

| Option | What it does |
| --- | --- |
| Module layout: `modules` | The modules in chain order, split by commas, for example `matrix, spot, matrix`. Default: `matrix`. At least one `matrix` is needed. |
| Module layout: `direction` | `horizontal` (modules side by side, canvas 5 pixels high) or `vertical` (modules stacked, canvas 5 pixels wide). Default: `horizontal`. The first matrix is the leftmost one, or the bottom one when vertical. |
| Add a preset (`name`, `text`) | Save a pixel art in the pixel art format. Shared by all cubes. |
| Edit a preset (`name`, `text`) | Change a saved preset. |
| Delete a preset (`name`) | Remove a saved preset. |

The canvas size follows the layout: two matrices side by side are 10x5, three are 15x5, two stacked are 5x10.

## Connection

The integration talks to the lamp in two ways:

- **LAN control** on TCP port **55443**: setup, power on and off, and messages from the lamp. Normal LAN control allows only about 60 commands per minute, which is about 1 frame per second.
- A **UDP session** on port **55444** for the frames. The integration opens the session, puts the lamp in direct mode inside it, and then sends frames without waiting for answers. A keep-alive goes out every 10 seconds.

Only outgoing connections are used, so no firewall port has to be opened on the Home Assistant host. If Home Assistant runs in a container, normal outgoing network access is enough.

What to expect:

- **Frame rate**: at most 25 frames per second. Smooth animation up to 40 fps was seen, but the lamp answers only about 30 messages per second on UDP, and keep-alives and commands share that. Higher `fps` values are cut to this limit.
- **Short blinks**: every 30 seconds, by its own clock, the lamp leaves direct mode and answers the next frame with "illegal request". The integration then holds the frames, puts direct mode back (once, and waits for the answer), and sends the picture again within a few milliseconds. This shows as a very short blink. It is normal and is only logged at debug level.
- **Frame size**: the lamp drops UDP messages over about 760 bytes. This is enough for about 6 matrices. With a bigger layout the integration logs a warning and uses LAN control (about 1 frame per second).
- **Fallback**: if the UDP session never worked with this lamp, the integration logs one warning and sends frames over LAN control at about 1 frame per second. While the background plays, UDP is tried again every 5 minutes. Once UDP has worked, a short network problem (the lamp stops answering for a few seconds) does not switch to LAN control: the integration tries UDP again after 1, 2 and then every 5 seconds.
- **LED order**: inside a matrix, LED 0 is at the bottom right, the LEDs go to the left along the row, and the rows go from the bottom up. The integration takes care of this, art is always written top-left first.

## Pixel art format

An art is a YAML mapping. This is a small arrow:

```yaml
name: arrow_demo
size: 5x5
palette:
  x: '#00b4ff'
fps: 8
frames:
  - |
    ..x..
    .xxx.
    x.x.x
    ..x..
    ..x..
```

| Key | Meaning |
| --- | --- |
| `name` | Name of the art. Needed in preset files and saved presets. |
| `size` | `WIDTHxHEIGHT`, for example `5x5` or `10x5`. |
| `palette` | Maps one character to a colour. `.` is always off (black). |
| `frames` | A list of frames, at least one. One frame means a still picture. |
| `fps` | Frames per second. Default: 5. |
| `spots` | Colours for the spot modules (see below). |
| `loop` | Accepted for compatibility, but not used. Use `repeat` in the `show` action. |

Frames are written **top-left first, row by row**, as you see the cube. Whitespace inside a row is ignored, so `. . x . .` works too.

Colours are `'#rrggbb'`, `off` (with or without quotes, both work), or `[r, g, b]` with values from 0 to 255.

### Raw arrays

Instead of a palette, a row can be a list of colours:

```yaml
name: red_dot
size: 2x1
frames:
  - - [[255, 0, 0], "off"]
```

A frame can also be a list of rows, each row a text or a list. Text rows and list rows can be mixed.

### Per-frame duration

Give a frame as a mapping with `pixels` and `duration` (seconds) to override `fps` for that frame:

```yaml
name: blink
size: 5x5
palette: {x: '#ffffff'}
frames:
  - pixels: |
      .....
      .....
      ..x..
      .....
      .....
    duration: 2
  - pixels: |
      .....
      .xxx.
      .xxx.
      .xxx.
      .....
    duration: 0.3
```

### Spots

Spot modules have no pixels. With no `spots` key they take the average colour of the frame. To set them, give one colour per spot module, in chain order:

```yaml
spots: ['#ff0000', '#0000ff']
```

### Fit

When an art is smaller than the cube canvas, the `show` action's `fit` option decides what happens:

| `fit` | Result |
| --- | --- |
| `error` | The action fails. This is the default. |
| `center` | The art sits in the middle, the rest is black. |
| `tile` | The art repeats to fill the canvas. |

An art bigger than the canvas always fails. The background always uses `center`.

## Presets

A preset is a named art. Names are found in three places. If the same name is in more than one place, the first one wins:

1. **Saved presets**: added in the integration options (stored by Home Assistant).
2. **Preset files**: `*.yaml` files in the `cubematrix` folder of your Home Assistant config folder. A file holds one art or a list of arts. After a change, run the `cubematrix.reload_presets` action. A broken file is skipped and logged.
3. **Built-in**: shipped with the integration.

Built-in arts, all 5x5:

- `arrow_up`, `arrow_down`, `arrow_left`, `arrow_right`: a running arrow with one empty line between arrows
- `blinds_open`, `blinds_close`: slats in a light and a dark colour, one after the other
- `check` (green), `check_red`
- `cross_red`, `cross_green`

## Generated effects

These need no art, they are calculated for any canvas size. Use them as a preset name:

| Name | Look |
| --- | --- |
| `fire` | Flames. This is the default background. |
| `rainbow` | A moving band of colours. |
| `plasma` | Slow flowing waves. |

An effect plays for 5 seconds by default. Use `duration` to change that, or `repeat: forever` to let it run.

## Actions

All actions except `reload_presets` are used on cube lights (`target: entity_id: light.my_cube`).

### `cubematrix.show`

Plays an art or effect on top of the background. When it ends, the cube goes on as `then` says.

| Field | Meaning | Default |
| --- | --- | --- |
| `preset` | Name of a preset. Give `preset` or `definition`, not both. | |
| `definition` | One art in the pixel art format, as YAML text or a mapping. | |
| `repeat` | How many times an animation plays: `1`, `2`, `3`, any number, or `forever`. | `1` |
| `duration` | How long the show lasts, in seconds. Ends the show even if the animation is not finished. | still picture or effect: 5 s; animation: until `repeat` is done |
| `fps` | Speed of the animation, instead of the art's own `fps`. | the art's `fps` |
| `then` | What comes after: `restore` (the background), `hold` (keep the last frame), `off` (black), or a preset name (shown until something else is played). | `restore` |
| `fit` | `error`, `center` or `tile`. | `error` |
| `wait` | If `true`, the action finishes only when the show part ends (not the `then` part). | `false` |
| `wake` | If `true`, the show also plays when the cube light is off. The light stays off, and the lamp goes off again when the show ends (`then` is not used). Without it, a show on a cube that is off does nothing. | `false` |

With `repeat: forever` and no `duration`, the show never ends by itself. Use `stop` or another `show`. A new `show` replaces the current one.

### `cubematrix.set_background`

| Field | Meaning |
| --- | --- |
| `preset` | Name of a preset, or `off` for black. Needed. |

The same can be done with the Background select. A new cube starts with `fire`.

### `cubematrix.stop`

Ends the current show and goes back to the background.

### `cubematrix.reload_presets`

Reads the preset files again. It has no target.

## Pixel card

The integration ships a dashboard card that shows the cube as it is now, pixel by pixel. Animations and effects play on the card at the same speed as on the cube. Spot modules are drawn as circles under the pixels. When the light is off, all pixels are dark.

The card loads by itself, there is no resource to add. After an update of the integration, reload the browser page.

Add it from the card picker (**Cube Matrix pixels**), or in YAML:

```yaml
type: custom:cubematrix-card
entity: light.desk_cube
title: Desk cube
```

| Option | Meaning |
| --- | --- |
| `entity` | The cube's light (any entity of the cube works). Needed. |
| `title` | A title above the pixels. Optional. |

The card shows colours as they are in the art, not dimmed by the brightness. The frames come over the Home Assistant websocket, they don't change any entity state, so nothing goes to the recorder.

## The lamp's button

- **Long press:** the lamp turns off, and the light in Home Assistant turns off with it. The integration doesn't turn the lamp back on. Turn the light on in Home Assistant (or with the button) to start again.
- **Turned on with the button** (or the Yeelight app): the light turns on and the background plays.
- **Short tap:** the lamp's own scenes are not used while the integration draws, so a tap does nothing by itself. Each tap fires a `tap` event on the Button entity, so an automation can decide what it does (see the example below).

## Automation examples

### Tap the button for the next picture

```yaml
automation:
  - alias: "Cube: next picture on tap"
    triggers:
      - trigger: state
        entity_id: event.cube_matrix_192_168_1_50_button
        not_from: unavailable
    conditions:
      - condition: template
        value_template: "{{ trigger.to_state.attributes.event_type == 'tap' }}"
    variables:
      pictures: [fire, rainbow, plasma]
      current: "{{ states('select.cube_matrix_192_168_1_50_background') }}"
    actions:
      - action: cubematrix.set_background
        target:
          entity_id: light.cube_matrix_192_168_1_50
        data:
          preset: >-
            {% set i = pictures.index(current) if current in pictures else -1 %}
            {{ pictures[(i + 1) % pictures | length] }}
```


### Desk up / down arrow

```yaml
automation:
  - alias: Desk arrow
    triggers:
      - trigger: state
        entity_id: cover.desk
        attribute: current_position
    actions:
      - action: cubematrix.show
        target:
          entity_id: light.desk_cube
        data:
          preset: >-
            {{ 'arrow_up' if trigger.to_state.attributes.current_position
               > trigger.from_state.attributes.current_position else 'arrow_down' }}
          repeat: 3
```

### An arrow running over two cubes

`wait: true` on the first `show` makes the action wait until the arrow has left the first cube. Then the second cube starts.

```yaml
actions:
  - action: cubematrix.show
    target:
      entity_id: light.cube_left
    data:
      preset: arrow_right
      wait: true
  - action: cubematrix.show
    target:
      entity_id: light.cube_right
    data:
      preset: arrow_right
```

### Fire by day, off at night

Use fixed times. The `fire` effect is the background in the day and the cube is black at night.

```yaml
automation:
  - alias: Cube fire in the morning
    triggers:
      - trigger: time
        at: "07:00:00"
    actions:
      - action: cubematrix.set_background
        target:
          entity_id: light.desk_cube
        data:
          preset: fire

  - alias: Cube off at night
    triggers:
      - trigger: time
        at: "23:00:00"
    actions:
      - action: cubematrix.set_background
        target:
          entity_id: light.desk_cube
        data:
          preset: "off"
```

### Play your own art once

```yaml
actions:
  - action: cubematrix.show
    target:
      entity_id: light.desk_cube
    data:
      duration: 10
      then: hold
      definition:
        name: heart
        size: 5x5
        palette: {r: '#ff0030'}
        frames:
          - |
            .r.r.
            rrrrr
            rrrrr
            .rrr.
            ..r..
```

## Troubleshooting

**The colour changes by itself, or the picture disappears.**
Matter, the Yeelight app or another integration changed the lamp's colour. The lamp then leaves direct mode. The integration notices this and recovers, but there can be a short flash. A still picture (for example the `off` background) is sent again every second, so it comes back within about a second. Every 30 seconds the lamp is also checked, which finds a lamp that lost power: the light becomes unavailable and comes back by itself. Do not control the same lamp from other apps or integrations while the cube is in use.

**The lamp ignores frames, or the cube stays dark or shows wrong pixels.**
- Check that **LAN Control** is on in the Yeelight app.
- Check that the IP in the integration is the lamp's current IP (use the DHCP reservation).
- Check the module layout in the options: the order and the number of `matrix` and `spot` modules must match your chain.
- Make sure the light is on.

**Animations are slow (about 1 frame per second) and the log says the UDP session doesn't work.**
The lamp didn't answer on UDP port 55444, so the integration sends frames over LAN control. Check that nothing between Home Assistant and the lamp blocks UDP to port 55444 (for example a firewall that blocks outgoing traffic, or a different network without a route). After you fix it, reload the integration, or wait: while the background plays, UDP is tried again every 5 minutes. A layout of more than about 6 matrices is always slow, see [Connection](#connection).

**The cube blinks for a moment now and then.**
The lamp leaves direct mode by itself every 30 seconds, and the integration puts it back within a few milliseconds. See [Connection](#connection).

## Development

The tests need Python 3.14 (Home Assistant 2026.10). Run them from the integration folder:

```sh
python3.14 -m venv .venv && .venv/bin/pip install -r requirements_test.txt && .venv/bin/pytest
```

The core modules (`artformat.py`, `layout.py`, `effects.py`, `presets.py`, `protocol.py`, `connection.py`, `player.py`) do not import Home Assistant, so they can be tested alone.

## License

MIT, see `LICENSE`.
