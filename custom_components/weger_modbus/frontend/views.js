// The panel's tabs. Every view returns nodes built from the current values.
import { bars, lines } from "./charts.js";
import { RANGES } from "./history.js";
import { Scheme } from "./scheme.js";
import { h, icon, moreInfo } from "./util.js";

const LEVELS = ["eco", "comfort", "standby", "night_cooling"];
const MODES = ["auto", "comfort", "eco", "off"];
const CLOSED = 5; // %, below this a damper counts as closed

const card = (title, ...children) => h("div", { class: "card" }, title ? h("h3", {}, title) : null, ...children);
const OIL = 10; // kWh in a litre of heating oil
const hint = (text) => h("p", { class: "hint" }, text);

export class Views {
  constructor(panel) {
    this.p = panel;
    this.c = panel.controls;
    this.scheme = new Scheme(panel);
  }

  get t() {
    return this.p.t;
  }

  get zones() {
    return Object.entries(this.p.system.zones);
  }

  section(title, cls, ...cards) {
    return h("section", { class: "floor" }, title ? h("h2", {}, title) : null, h("div", { class: `cards ${cls}` }, ...cards));
  }

  more(key) {
    return () => moreInfo(this.p, this.c.id(key));
  }

  // A damper that is not closed matters only while air is supplied.
  leaks(zone) {
    const { c } = this;
    return c.on("supply_fan") && c.raw(`zone_${zone}_zone_mode`) === "off" && c.value(`zone_${zone}_damper`) > CLOSED;
  }

  // ── Overview ────────────────────────────────────────────────────────────
  overview() {
    return [
      this.chips(), this.alert(), this.air(),
      this.section(this.t.tabs.zones, "two", this.zones.map(([zone, name]) => this.zoneTile(zone, name))),
      this.section(this.t.last_day, "two", this.airflowChart(), this.temperatureChart()),
    ];
  }

  chips() {
    const { t, c } = this;
    if (!this.p.system.available) return h("div", { class: "summary" }, h("span", { class: "chip bad" }, icon("lan-disconnect"), t.offline));
    const running = c.on("supply_fan");
    const locked = c.locked;
    return h("div", { class: "summary" },
      h("button", { class: `chip lock ${locked ? "" : "warn"}`, onclick: this.more("read_only") }, icon(locked ? "lock-outline" : "lock-open-variant-outline"), locked ? t.locked : t.unlocked),
      h("span", { class: `chip ${running ? "ok" : ""}` }, icon(running ? "fan" : "fan-off"), running ? t.running : t.idle),
      c.on("airflow_problem") ? h("button", { class: "chip bad", onclick: this.more("airflow_problem") }, icon("alert-circle-outline"), t.too_high) : null,
      running && c.on("heating") ? h("span", { class: "chip heat" }, icon("radiator"), t.heating) : null);
  }

  alert() {
    const { t, c } = this;
    if (!c.on("airflow_problem")) return null;
    const factor = c.value("supply_airflow") / (c.value("airflow_setpoint") || 1);
    return h("div", { class: "card alertcard" }, icon("alert-outline"),
      h("div", {}, h("b", {}, t.too_high), hint(t.too_high_text(c.format("supply_airflow"), c.format("airflow_setpoint"), this.p.number(factor)))));
  }

  air() {
    return h("div", { class: "card air" }, this.scheme.node());
  }

  zoneTile(zone, name) {
    const { t, c } = this;
    const key = (part) => `zone_${zone}_${part}`;
    const active = c.raw(key("zone_mode")) !== null && c.raw(key("zone_mode")) !== "off";
    const badge = (ico, text, cls = "") => h("span", { class: `badge ${cls}` }, icon(ico), text);
    return h("button", { class: `tile ${active ? "running" : ""}`, onclick: () => this.p.setTab("zones") },
      h("div", { class: "top" }, icon(zone === "1" ? "chef-hat" : "silverware-fork-knife"), h("span", { class: "name" }, name), icon("chevron-right")),
      h("div", { class: "temps" }, h("span", { class: "big" }, c.format(key("zone_mode"))),
        h("span", { class: "target" }, `${t.by} ${c.format(key("mode_source"))}`)),
      h("div", { class: "badges" },
        badge("calendar-clock", `${t.schedule}: ${c.format(key("schedule_mode"))}`),
        badge("weather-windy", `${t.setpoint} ${c.format(key("supply_airflow_setpoint"))}`),
        c.value(key("heat_power")) > 0 ? badge("radiator", c.format(key("heat_power"), 0)) : null,
        this.leaks(zone) ? badge("valve", t.damper_open, "warn") : null));
  }

  // ── Zones ───────────────────────────────────────────────────────────────
  zonesView() {
    const { t, c } = this;
    return [this.chips(), this.zones.map(([zone, name]) => {
      const key = (part) => `zone_${zone}_${part}`;
      const extract = zone === "2";
      return this.section(name, "two",
        card(t.choose, c.segment(key("local_mode"), MODES), hint(t.mode_hint), h("h3", {}, t.live), h("div", {}, ["zone_mode", "mode_source", "schedule_mode", "supply_airflow_setpoint", "extract_airflow_setpoint", "damper", "heat_power", "heat_energy"].map((part) => c.kv(key(part))))),
        card(t.airflows, this.settings([t.mode, t.supply, extract ? t.extract : null],
          (level) => [key(`supply_airflow_${level}`), extract ? key(`extract_airflow_${level}`) : null], c.raw(key("zone_mode")), 0)));
    })];
  }

  // A table while locked, else buttons to change the values.
  settings(heads, keys, current, digits) {
    const { t, c } = this;
    if (c.locked) return [this.table(heads, keys, current, digits), hint(t.locked_hint)];
    return [h("div", { class: "steps" }, LEVELS.map((level) => {
      const rows = keys(level).map((key, i) => (key && c.id(key) ? c.stepper(key, digits, heads[i + 1]) : null)).filter(Boolean);
      return rows.length ? [h("h4", {}, t.modes[level]), rows] : null;
    })), hint(t.unlocked_hint)];
  }

  // One row per mode; the current mode stands out.
  table(heads, keys, current, digits) {
    const { t, c } = this;
    return h("table", {}, h("thead", {}, h("tr", {}, heads.filter(Boolean).map((text) => h("th", { scope: "col" }, text)))),
      h("tbody", {}, LEVELS.map((level) => {
        const cells = keys(level).filter(Boolean);
        if (cells.every((key) => c.value(key) === null)) return null;
        return h("tr", { class: level === current ? "now" : "" }, h("td", {}, t.modes[level]), cells.map((key) => h("td", {}, c.format(key, digits))));
      })));
  }

  // ── Trends ──────────────────────────────────────────────────────────────
  trends() {
    const { t } = this;
    const { history } = this.p;
    const { range } = history;
    const zones = (part) => this.zones.map(([n, name]) => ({ key: `zone_${n}_${part}`, name, cls: `s-zone${n}` }));
    const choice = h("div", { class: "ranges" }, h("div", { class: "segment" }, Object.keys(RANGES).map((key) => h("button", {
      class: key === range ? "active" : "", "aria-pressed": String(key === range), onclick: () => history.choose(key) }, t.ranges[key]))));
    return [choice, this.section(null, "two", this.airflowChart(range),
      this.chart(t.pressure_chart, "Pa", [{ key: "supply_pressure", cls: "s-supply" }, { key: "supply_pressure_setpoint", cls: "s-target" }], {}, range),
      this.chart(t.speed_chart, "%", [{ key: "supply_fan_speed", cls: "s-supply" }, { key: "extract_fan_speed_zone_2", cls: "s-extract" }, { key: "heating_output", cls: "s-heat" }], { digits: 1 }, range),
      this.chart(t.damper_chart, "%", zones("damper").map((one, i) => ({ ...one, cls: `${one.cls}${i ? "" : " wide"}` })), { digits: 1 }, range),
      this.temperatureChart(range),
      this.chart(t.heat_chart, "W", zones("heat_power"), {}, range)),
    this.section(t.heat_days, "two", this.heatChart(), this.heatTable())];
  }

  heatSeries() {
    return this.zones.map(([n, name]) => ({ name, cls: `s-zone${n}`, points: this.p.history.get(`zone_${n}_heat_energy`, "heat") }));
  }

  heatChart() {
    const drawn = bars(this.heatSeries(), { number: (v, d) => this.p.number(v, d), locale: this.p.locale, unit: "kWh", total: this.t.total });
    return card(this.t.heat_chart_days, drawn ?? hint(this.t.no_history));
  }

  // Heat of today and the last week, with oil and costs once a price is set.
  heatTable() {
    const { t, p } = this;
    const { oil_price: price, efficiency } = p.system;
    const midnight = new Date().setHours(0, 0, 0, 0);
    const week = new Date(midnight);
    week.setDate(week.getDate() - 6);
    const series = this.heatSeries();
    const sum = (one, from) => (one.points ?? []).reduce((all, [time, value]) => (time >= from ? all + Math.max(0, value) : all), 0);
    const today = series.map((one) => sum(one, midnight));
    const seven = series.map((one) => sum(one, week.getTime()));
    const add = (values) => values.reduce((a, b) => a + b, 0);
    const row = (name, a, b) => h("tr", {}, h("td", {}, name), h("td", {}, a), h("td", {}, b));
    const kwh = (value) => `${p.number(value, 1)} kWh`;
    const litres = (value) => value / OIL / (efficiency / 100);
    const money = (value) => new Intl.NumberFormat(p.locale, { style: "currency", currency: "EUR" }).format(litres(value) * price);
    return card(t.heat_sum,
      h("table", {}, h("thead", {}, h("tr", {}, ["", t.today, t.seven].map((text) => h("th", { scope: "col" }, text)))),
        h("tbody", {}, series.map((one, i) => row(one.name, kwh(today[i]), kwh(seven[i]))), row(t.total, kwh(add(today)), kwh(add(seven))),
          price ? [row(t.oil, `${p.number(litres(add(today)), 1)} l`, `${p.number(litres(add(seven)), 1)} l`), row(t.costs, money(add(today)), money(add(seven)))] : null)),
      hint(t.heat_hint), hint(price ? t.price_hint(p.number(price, 2), p.number(efficiency, 0)) : t.no_price));
  }

  chart(title, unit, series, options = {}, range = "day") {
    const drawn = lines(series.map((one) => ({ name: one.name ?? this.c.label(one.key), cls: one.cls, points: this.p.history.get(one.key, range) })),
      { number: (v, d) => this.p.number(v, d), locale: this.p.locale, unit, days: RANGES[range], ...options });
    return card(title, drawn ?? hint(this.t.no_history));
  }

  airflowChart(range) {
    return this.chart(this.t.airflow_chart, "m³/h", [
      { key: "supply_airflow", cls: "s-supply" }, { key: "airflow_setpoint", cls: "s-target" }, { key: "extract_airflow_zone_2", cls: "s-extract" }], {}, range);
  }

  temperatureChart(range) {
    return this.chart(this.t.temperature_chart, "°C", [
      { key: "supply_air_temperature", cls: "s-supply" }, { key: "extract_air_temperature", cls: "s-extract" }, { key: "outdoor_air_temperature", cls: "s-outdoor" }], { digits: 1, zero: false }, range);
  }

  // ── Service ─────────────────────────────────────────────────────────────
  service() {
    const { t, c } = this;
    const list = (keys) => h("div", {}, keys.map((key) => c.kv(key)));
    const mode = c.raw("mode");
    return [
      this.chips(),
      this.section(null, "two",
        card(t.unit, list(["mode", "local_mode", "supply_fan", "extract_fan_zone_2", "extract_fan_zone_1", "heating", "heating_output", "heat_power", "heat_energy", "cooling", "cooling_output", "heating_setpoint", "cooling_setpoint"]),
          hint(t.hood_hint), hint(`${t.version}: ${this.p.system.version}`)),
        card(t.temperatures, this.settings([t.mode, t.heat, t.cool], (level) => [`heating_${level}`, `cooling_${level}`], mode, 1), hint(t.shared_hint),
          hint(t.limits(c.format("supply_temperature_min", 1), c.format("supply_temperature_max", 1)))),
        card(t.pressures, this.table([t.mode, t.pressure], (level) => [`pressure_${level}`], mode, 0))),
    ];
  }
}
