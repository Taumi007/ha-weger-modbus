// Values by their key of the integration, from the entity or the last reading.
import { debounce, h, icon, moreInfo, num } from "./util.js";

const DOMAIN = "weger_modbus";

export class Controls {
  constructor(panel) {
    this.p = panel;
    this.pending = new Map(); // entity ID → value shown until HA confirms it
    this.senders = new Map();
  }

  id(key) {
    return this.p.system?.entities[key];
  }

  // Nothing can be changed while the unit's switch "read only" is on.
  get locked() {
    return !this.p.system.available || this.raw("read_only") !== "off";
  }

  // State of the entity, null without one or while the unit does not answer.
  state(key) {
    const st = this.p.hass.states[this.id(key)];
    return st && st.state !== "unavailable" && st.state !== "unknown" ? st : null;
  }

  value(key) {
    if (this.id(key)) return num(this.state(key)?.state);
    return this.p.system.available ? num(this.p.system.values[key]) : null;
  }

  raw(key) {
    return this.state(key)?.state ?? null;
  }

  on(key) {
    return this.raw(key) === "on";
  }

  // Backend translation of a state, e.g. "state.auto".
  text(key, path) {
    return this.p.localize?.(`component.${DOMAIN}.entity.${this.id(key)?.split(".")[0]}.${key.replace(/^zone_\d_/, "")}.${path}`) || null;
  }

  label(key) {
    const domain = this.id(key)?.split(".")[0] ?? "sensor";
    const zone = key.match(/^(.*)_zone_(\d)$/);
    const name = zone ? `${zone[1]}_of` : key.replace(/^zone_\d_/, "");
    const text = this.p.localize?.(`component.${DOMAIN}.entity.${domain}.${name}.name`, zone ? { zone: this.p.system.zones[zone[2]] } : undefined);
    return text ? text.replace("{zone}", zone ? this.p.system.zones[zone[2]] : "") : this.state(key)?.attributes.friendly_name ?? key;
  }

  format(key, digits) {
    const value = this.value(key);
    if (value !== null) {
      const unit = this.state(key)?.attributes.unit_of_measurement ?? this.p.system.units[key];
      return `${this.p.number(value, digits ?? (Number.isInteger(value) ? 0 : 1))}${unit ? ` ${unit}` : ""}`;
    }
    const st = this.state(key);
    return st ? this.p.hass.formatEntityState?.(st) ?? st.state : "–";
  }

  async call(key, service, data) {
    const entity = this.id(key);
    const value = Object.values(data)[0] ?? service;
    this.pending.set(entity, value);
    this.p.update();
    try {
      await this.p.hass.callService(entity.split(".")[0], service, data, { entity_id: entity });
    } catch {
      // Home Assistant's frontend already showed the message.
    } finally {
      if (this.pending.get(entity) === value) this.pending.delete(entity);
      this.p.update();
    }
  }

  // A row with name and value; a tap opens the history.
  kv(key, digits) {
    if (!this.id(key)) return null;
    return h("button", { class: "st-kv", onclick: () => moreInfo(this.p, this.id(key)) },
      h("span", { class: "k" }, this.label(key)), h("span", { class: "v" }, this.format(key, digits)));
  }

  stepper(key, digits = 1, label = this.label(key)) {
    const st = this.state(key);
    if (!st) return null;
    const id = this.id(key);
    const { min, max, step, unit_of_measurement: unit } = st.attributes;
    const shown = this.pending.get(id) ?? num(st.state);
    if (!this.senders.has(id)) this.senders.set(id, debounce((value) => this.call(key, "set_value", { value }), 900));
    const move = (dir) => () => {
      const from = this.pending.get(id) ?? num(this.state(key)?.state) ?? min;
      const value = Number(Math.min(max, Math.max(min, from + dir * step)).toFixed(2));
      this.pending.set(id, value);
      this.senders.get(id)(value);
      this.p.update();
    };
    return h("div", { class: "stepper" },
      h("span", { class: "lbl" }, label),
      h("button", { class: "icon-btn", title: `${label} −`, disabled: this.locked || shown !== null && shown <= min, onclick: move(-1) }, icon("minus")),
      h("span", { class: `val ${this.pending.has(id) ? "pending" : ""}` }, shown === null ? "–" : `${this.p.number(shown, digits)}${unit ? ` ${unit}` : ""}`),
      h("button", { class: "icon-btn", title: `${label} +`, disabled: this.locked || shown !== null && shown >= max, onclick: move(1) }, icon("plus")));
  }

  segment(key, order) {
    const st = this.state(key);
    if (!st) return null;
    const pending = this.pending.get(this.id(key));
    const current = pending ?? st.state;
    const options = order ?? st.attributes.options ?? [];
    return h("div", { class: `segment ${options.length > 4 ? "many" : ""} ${pending ? "pending" : ""}` },
      options.map((option) => h("button", {
        class: option === current ? "active" : "", disabled: this.locked, "aria-pressed": String(option === current),
        onclick: () => option !== current && this.call(key, "select_option", { option }),
      }, this.text(key, `state.${option}`) ?? option)));
  }
}
