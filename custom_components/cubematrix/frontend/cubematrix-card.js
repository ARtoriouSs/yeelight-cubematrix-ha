// Live view of a Cube Matrix: every pixel as the cube shows it now

const DOMAIN = "cubematrix";
const RETRY_MS = 5000;
const RESUBSCRIBE_MS = 2000;
const OFF_PIXEL = "rgba(127, 127, 127, 0.14)";

class CubeMatrixCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._frame = null;
    this._unsubscribe = null;
    this._subscribing = false;
    this._retry = null;
  }

  static getConfigForm() {
    return {
      schema: [
        {
          name: "entity",
          required: true,
          selector: { entity: { filter: { integration: DOMAIN, domain: "light" } } },
        },
        { name: "title", selector: { text: {} } },
      ],
    };
  }

  static getStubConfig(hass) {
    const entities = hass.entities || {};
    const entity = Object.keys(entities).find(
      (id) => id.startsWith("light.") && entities[id].platform === DOMAIN,
    );
    return { entity: entity || "" };
  }

  setConfig(config) {
    if (!config || !config.entity) {
      throw new Error("Set entity to a Cube Matrix light");
    }
    const changed = this._config && this._config.entity !== config.entity;
    this._config = config;
    this._build();
    if (changed) {
      this._stop();
      this._frame = null;
      this._start();
    }
    this._draw();
  }

  set hass(hass) {
    this._hass = hass;
    this._start();
  }

  connectedCallback() {
    this._start();
    this._draw();
  }

  disconnectedCallback() {
    this._stop();
  }

  getCardSize() {
    return 3;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 3 };
  }

  _build() {
    const title = this._config.title;
    this.shadowRoot.innerHTML = `
      <style>
        ha-card { padding: 12px; }
        .title { font-size: 16px; font-weight: 500; margin: 0 0 8px; }
        canvas { display: block; width: 100%; }
        .error { color: var(--error-color); font-size: 14px; }
      </style>
      <ha-card>
        ${title ? `<div class="title"></div>` : ""}
        <canvas></canvas>
        <div class="error" hidden></div>
      </ha-card>
    `;
    if (title) {
      this.shadowRoot.querySelector(".title").textContent = title;
    }
    this._canvas = this.shadowRoot.querySelector("canvas");
    this._error = this.shadowRoot.querySelector(".error");
    if (this._observer) {
      this._observer.disconnect();
    }
    this._observer = new ResizeObserver(() => this._draw());
    this._observer.observe(this._canvas);
  }

  async _start() {
    if (!this._hass || !this._config || !this.isConnected) {
      return;
    }
    if (this._unsubscribe || this._subscribing || this._retry) {
      return;
    }
    this._subscribing = true;
    const entity = this._config.entity;
    try {
      const unsubscribe = await this._hass.connection.subscribeMessage(
        (message) => this._onMessage(message),
        { type: `${DOMAIN}/frames`, entity_id: entity },
      );
      // The card may have been removed or moved to another cube meanwhile
      if (!this.isConnected || this._config.entity !== entity) {
        unsubscribe();
      } else {
        this._unsubscribe = unsubscribe;
        this._showError(null);
      }
    } catch (err) {
      this._showError(`${entity}: ${err.message || err.code || err}`);
      this._later(RETRY_MS);
    } finally {
      this._subscribing = false;
    }
  }

  _stop() {
    if (this._retry) {
      clearTimeout(this._retry);
      this._retry = null;
    }
    if (this._unsubscribe) {
      // The subscription may be gone already after a reconnect
      this._unsubscribe().catch(() => {});
      this._unsubscribe = null;
    }
  }

  _later(ms) {
    this._retry = setTimeout(() => {
      this._retry = null;
      this._start();
    }, ms);
  }

  _onMessage(message) {
    if (message.closed) {
      // The entry was unloaded, for example after a layout change. Drop the old
      // subscription, or the connection would make it again after a reconnect
      this._stop();
      this._later(RESUBSCRIBE_MS);
      return;
    }
    this._frame = message;
    this._draw();
  }

  _showError(text) {
    if (!this._error) {
      return;
    }
    this._error.hidden = !text;
    this._error.textContent = text || "";
  }

  _draw() {
    const canvas = this._canvas;
    const frame = this._frame;
    if (!canvas) {
      return;
    }
    const width = frame ? frame.width : 5;
    const height = frame ? frame.height : 5;
    const spots = frame && frame.spots ? frame.spots : [];
    const cssWidth = canvas.clientWidth;
    if (!cssWidth) {
      return;
    }
    const cell = cssWidth / width;
    // Spots sit in one row under the pixels
    const spotRow = spots.length ? cell * 1.2 : 0;
    const cssHeight = cell * height + spotRow;
    const scale = window.devicePixelRatio || 1;
    canvas.style.height = `${cssHeight}px`;
    canvas.width = Math.round(cssWidth * scale);
    canvas.height = Math.round(cssHeight * scale);
    const context = canvas.getContext("2d");
    context.setTransform(scale, 0, 0, scale, 0, 0);
    context.clearRect(0, 0, cssWidth, cssHeight);

    const gap = cell * 0.1;
    const size = cell - gap;
    const radius = cell * 0.12;
    const pixels = frame ? frame.pixels : null;
    for (let y = 0; y < height; y++) {
      for (let x = 0; x < width; x++) {
        const index = (y * width + x) * 6;
        context.fillStyle = this._colour(pixels ? pixels.slice(index, index + 6) : null);
        context.beginPath();
        context.roundRect(x * cell + gap / 2, y * cell + gap / 2, size, size, radius);
        context.fill();
      }
    }

    const spotSize = cell * 0.7;
    const top = cell * height + (spotRow - spotSize) / 2;
    const left = (cssWidth - spots.length * cell) / 2;
    spots.forEach((spot, index) => {
      context.fillStyle = this._colour(pixels ? spot : null);
      context.beginPath();
      context.arc(left + index * cell + cell / 2, top + spotSize / 2, spotSize / 2, 0, 2 * Math.PI);
      context.fill();
    });
  }

  _colour(hex) {
    if (!hex || hex === "000000") {
      return OFF_PIXEL;
    }
    return `#${hex}`;
  }
}

if (!customElements.get("cubematrix-card")) {
  customElements.define("cubematrix-card", CubeMatrixCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "cubematrix-card",
    name: "Cube Matrix pixels",
    description: "Shows every pixel of a Yeelight Cube Matrix as the cube shows it now",
    preview: true,
    documentationURL: "https://github.com/ARtoriouSs/yeelight-cubematrix-ha",
  });
}
