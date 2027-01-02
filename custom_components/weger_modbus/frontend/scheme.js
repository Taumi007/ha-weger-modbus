// The unit as on its own display, with air that moves. The node outlives the
// redraws of the panel, so the particles and fans do not start over.
import { h, moreInfo } from "./util.js";

const NS = "http://www.w3.org/2000/svg";
const COLD = [64, 156, 240], HOT = [255, 128, 32], ICE = [40, 200, 235], USED = [226, 166, 30], WASTE = [178, 92, 70];
const NARROW = 640; // px, below this the parts stand on top of each other
const FULL_FLOW = 6500; // m³/h drawn with all particles

// Where the parts are. Paths: x, y, half width of the stream, share of the
// way through the heating (0 outdoor air, 1 supply air).
const WIDE = {
  w: 1000, h: 474, duct: 44,
  extract: {
    1: { box: [120, 44, 300, 112], fan: [270, 100, 40], ends: [[30, 100], [510, 100]], speed: [270, 176], temp: null },
    2: { box: [600, 44, 280, 112], fan: [730, 100, 40], filter: [830, 100], louver: [636, 100], ends: [[530, 100], [972, 100]], speed: [676, 176], flow: [784, 176], temp: [926, 176] },
  },
  box: [330, 262, 560, 140], fan: [410, 332, 50], cooler: [540, 332], heater: [635, 332], filter: [740, 332], inlet: [[820, 196], [820, 262]], louver: [820, 232],
  outlet: [[330, 332], [262, 332]], outdoor: [910, 226, 164], supply: [262, 232, 130],
  flow: [410, 424, 132, 24], speed: [370, 454], pressure: [450, 454], heat: [635, 424], power: [635, 454], cool: [540, 424],
  rooms: { 1: [6, 236, 146, 78], 2: [6, 350, 146, 78] },
  dampers: { 1: [206, 275, 0, 206, 315], 2: [206, 389, 0, 206, 429] },
  ducts: (zone) => [[262, 332], [262, zone === "1" ? 275 : 389], [152, zone === "1" ? 275 : 389]],
  path: (zone) => {
    const y = zone === "1" ? 275 : 389;
    return [[820, 196, 14, 0], [820, 262, 16, 0], [820, 332, 40, 0], [740, 332, 54, 0], [665, 332, 54, 0], [605, 332, 54, 1], [470, 332, 44, 1], [340, 332, 18, 1], [262, 332, 14, 1], [262, y, 14, 1], [156, y, 15, 1]];
  },
};
const TALL = {
  w: 400, h: 772, duct: 34,
  extract: {
    1: { box: [84, 30, 232, 84], fan: [200, 72, 30], ends: [[8, 72], [392, 72]], speed: [200, 132], temp: null },
    2: { box: [84, 184, 232, 84], fan: [200, 226, 30], filter: [282, 226], louver: [112, 226], ends: [[8, 226], [392, 226]], speed: [110, 286], flow: [212, 286], temp: [330, 286] },
  },
  box: [12, 384, 376, 104], fan: [102, 436, 38], cooler: [186, 436], heater: [246, 436], filter: [302, 436], inlet: [[352, 328], [352, 384]], louver: [352, 356],
  outlet: [[34, 488], [34, 594]], outdoor: [246, 350, 158], supply: [226, 562, 130],
  flow: [121, 510, 124, 24], speed: [96, 538], pressure: [174, 538], heat: [290, 508], power: [290, 536], cool: [218, 508],
  rooms: { 1: [4, 688, 190, 80], 2: [206, 688, 190, 80] },
  dampers: { 1: [99, 644, 90, 158, 644], 2: [301, 644, 90, 360, 644] },
  ducts: (zone) => (zone === "1" ? [[34, 488], [34, 594], [99, 594], [99, 688]] : [[34, 488], [34, 594], [301, 594], [301, 688]]),
  path: (zone) => {
    const x = zone === "1" ? 99 : 301;
    return [[352, 328, 10, 0], [352, 384, 11, 0], [348, 436, 26, 0], [302, 436, 38, 0], [264, 436, 38, 0], [228, 436, 38, 1], [140, 436, 32, 1], [34, 436, 14, 1], [34, 594, 10, 1], [x, 594, 10, 1], [x, 684, 11, 1]];
  },
};

function s(tag, attrs = {}, ...children) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (typeof v === "function") el.addEventListener(k.slice(2), v);
    else if (v !== null && v !== undefined) el.setAttribute(k, v);
  }
  el.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined));
  return el;
}

const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const line = (points) => `M${points.map(([x, y]) => `${x} ${y}`).join("L")}`;

// Points every 4 units, with round corners.
function sample(points) {
  const round = [points[0]];
  for (let i = 1; i < points.length - 1; i++) {
    const [a, b, c] = [points[i - 1], points[i], points[i + 1]];
    const la = Math.hypot(b[0] - a[0], b[1] - a[1]), lc = Math.hypot(c[0] - b[0], c[1] - b[1]);
    const r = Math.min(26, la / 2, lc / 2);
    const from = mix(b, a, r / la), to = mix(b, c, r / lc);
    for (let k = 0; k <= 6; k++) round.push(mix(mix(from, b, k / 6), mix(b, to, k / 6), k / 6));
  }
  round.push(points[points.length - 1]);
  const out = [];
  let rest = 0;
  for (let i = 1; i < round.length; i++) {
    const [a, b] = [round[i - 1], round[i]];
    const length = Math.hypot(b[0] - a[0], b[1] - a[1]);
    if (!length) continue;
    const nx = -(b[1] - a[1]) / length, ny = (b[0] - a[0]) / length;
    let at = rest;
    for (; at < length; at += 4) out.push([...mix(a, b, at / length), nx, ny]);
    rest = at - length;
  }
  return out; // x, y, half width, phase, normal
}

export class Scheme {
  constructor(panel) {
    this.p = panel;
    this.angles = new Map();
    this.particles = new Map(); // stream → particles
    this.still = matchMedia("(prefers-reduced-motion: reduce)");
    this.still.addEventListener("change", () => this.play());
    this.root = h("div", { class: "scheme" });
    new ResizeObserver(() => this.root.isConnected && this.fit()).observe(this.root);
    new IntersectionObserver(([entry]) => {
      this.visible = entry.isIntersecting;
      this.play();
    }).observe(this.root);
  }

  get c() {
    return this.p.controls;
  }

  // The current node; the panel puts it into every new view.
  node() {
    this.update();
    return this.root;
  }

  fit() {
    const width = this.root.clientWidth;
    if (!width) return;
    const layout = width < NARROW ? TALL : WIDE;
    if (layout !== this.layout) {
      this.layout = layout;
      this.built = null;
      this.update();
    }
    const scale = width / layout.w, dpr = Math.min(window.devicePixelRatio || 1, 2);
    this.canvas.width = Math.round(width * dpr);
    this.canvas.height = Math.round(layout.h * scale * dpr);
    this.canvas.getContext("2d").setTransform(scale * dpr, 0, 0, scale * dpr, 0, 0);
    this.play();
  }

  // ── Drawing ─────────────────────────────────────────────────────────────
  build() {
    const L = (this.layout ??= WIDE), { t } = this.p;
    this.updates = [];
    this.fans = [];
    this.dark = null;
    const view = { viewBox: `0 0 ${L.w} ${L.h}` };
    const zones = Object.keys(L.rooms);
    const duct = (points) => [["dw", L.duct + 5], ["di", L.duct]].map(([cls, width]) => s("path", { class: cls, d: line(points), "stroke-width": width }));
    const casing = ([x, y, w, height]) => s("rect", { class: "casing", x, y, width: w, height, rx: 10 });
    const ducts = [...zones.map((zone) => L.ducts(zone)), L.inlet, L.outlet, ...zones.map((zone) => L.extract[zone].ends)];
    // All walls first, so that joined ducts are open to each other.
    const drawn = ducts.map(duct);
    const inner = L.box[3] - 12;
    this.canvas = h("canvas", { "aria-hidden": "true" });
    this.root.replaceChildren(
      s("svg", { ...view, "aria-hidden": "true" },
        s("defs", {}, s("linearGradient", { id: "metal", x1: 0, y1: 0, x2: 0, y2: 1 }, s("stop", { offset: 0, class: "m1" }), s("stop", { offset: 1, class: "m2" }))),
        drawn.map((d) => d[0]), drawn.map((d) => d[1]),
        casing(L.box), zones.map((zone) => casing(L.extract[zone].box)),
        this.louver(L.louver, L.duct, 90), this.filter(L.filter, inner), this.coil(L.cooler, inner, "cool"), this.coil(L.heater, inner, "heat"),
        this.fan(L.fan, "supply_fan", "supply_fan_speed"),
        zones.map((zone) => {
          const e = L.extract[zone];
          return [e.filter ? this.filter(e.filter, e.box[3] - 12) : null, e.louver ? this.louver(e.louver, e.box[3] - 16, 0) : null,
            this.fan(e.fan, `extract_fan_zone_${zone}`, `extract_fan_speed_zone_${zone}`), this.arrows(e.ends)];
        }),
        zones.map((zone) => this.damper(zone))),
      this.canvas,
      s("svg", { ...view, class: "over", role: "group", "aria-label": t.scheme },
        zones.map((zone) => {
          const e = L.extract[zone], [x, y, w] = e.box;
          return [s("text", { class: "title", x: x + w / 2, y: y - 12, "text-anchor": "middle" }, `${t.extract} ${this.p.system.zones[zone]}`),
            this.chip(e.speed, `extract_fan_speed_zone_${zone}`, 1, { w: 74 }),
            e.flow ? this.chip(e.flow, `extract_airflow_zone_${zone}`, 0, { w: 100 }) : null,
            e.temp ? this.chip(e.temp, "extract_air_temperature", 1, { w: 78 }) : null];
        }),
        this.chip(L.outdoor, "outdoor_air_temperature", 1, { w: L.outdoor[2], label: t.outdoor, cls: "plain" }),
        this.chip(L.supply, "supply_air_temperature", 1, { w: L.supply[2], label: t.supply }),
        this.chip(L.flow, "supply_airflow", 0, { w: L.flow[2], cls: "strong", state: () => (this.c.on("airflow_problem") ? "bad" : "") }),
        this.chip(L.speed, "supply_fan_speed", 1, { w: 74 }), this.chip(L.pressure, "supply_pressure", 0, { w: 74 }),
        this.chip(L.heat, "heating_output", 1, { w: 74, state: () => (this.c.on("heating") ? "heat" : "") }),
        this.c.id("heat_power") ? this.chip(L.power, "heat_power", 1, { w: 74, kilo: true, state: () => (this.c.value("heat_power") > 0 ? "heat" : "") }) : null,
        this.chip(L.cool, "cooling_output", 1, { w: L === TALL ? 62 : 74, state: () => (this.c.value("cooling_output") > 0 ? "cool" : "") }),
        zones.map((zone) => [this.room(zone), this.chip(L.dampers[zone].slice(3), `zone_${zone}_damper`, 1, { w: 70, state: () => (this.p.views.leaks(zone) ? "warn" : "") })])));
    this.streams = {
      ...Object.fromEntries(zones.map((zone) => [`supply${zone}`, sample(L.path(zone))])),
      ...Object.fromEntries(zones.map((zone) => {
        const { ends: [[x0, y], [x1]], box: [x, , w, height] } = L.extract[zone], half = height / 2 - 14, slim = L.duct / 2 - 7;
        return [`extract${zone}`, sample([[x1, y, slim, 0], [x + w, y, slim, 0], [x + w - 30, y, half, 0.1], [x + 30, y, half, 0.9], [x, y, slim, 1], [x0, y, slim, 1]])];
      })),
    };
    this.particles.clear();
  }

  // A value that opens its details.
  chip([x, y], key, digits, { w, label = "", cls = "", kilo = false, state = () => "" }) {
    const height = cls === "strong" ? 26 : 22;
    const text = s("text", { x, y: y + (cls === "strong" ? 6 : 5), "text-anchor": "middle" });
    const el = this.button(`chipv ${cls}`, () => moreInfo(this.p, this.c.id(key)),
      s("rect", { x: x - w / 2, y: y - height / 2, width: w, height, rx: height / 2 }), text);
    this.updates.push(() => {
      const watts = kilo ? this.c.value(key) : null;
      const value = watts === null ? this.c.format(key, digits) : `${this.p.number(watts / 1000, digits)} kW`;
      text.replaceChildren(...(label ? [s("tspan", { class: "lb" }, `${label} `)] : []), value);
      el.setAttribute("class", `chipv ${cls} ${state()}`);
      el.setAttribute("aria-label", `${this.c.label(key)}: ${value}`);
    });
    return el;
  }

  button(cls, act, ...children) {
    return s("g", { class: cls, role: "button", tabindex: 0, onclick: act, onkeydown: (e) => ["Enter", " "].includes(e.key) && (e.preventDefault(), act()) }, children);
  }

  room(zone) {
    const [x, y, w, height] = this.layout.rooms[zone], key = (part) => `zone_${zone}_${part}`;
    const mode = s("text", { class: "mode", x: x + 14, y: y + 47 }), target = s("text", { class: "lb", x: x + 14, y: y + 66 });
    const el = this.button("room", () => this.p.setTab("zones"), s("rect", { x, y, width: w, height, rx: 12 }),
      s("text", { class: "title", x: x + 14, y: y + 24 }, this.p.system.zones[zone]), mode, target);
    this.updates.push(() => {
      mode.textContent = this.c.format(key("zone_mode"));
      target.textContent = `${this.p.t.setpoint} ${this.c.format(key("supply_airflow_setpoint"))}`;
      el.setAttribute("class", `room ${this.active(zone) ? "on" : ""}`);
    });
    return el;
  }

  fan([x, y, r], key, speed) {
    const blade = `M0 ${-r * 0.2}C${r * 0.5} ${-r * 0.35} ${r * 0.62} ${-r * 0.62} ${r * 0.3} ${-r * 0.84}C${r * 0.1} ${-r * 0.7} ${-r * 0.08} ${-r * 0.5} 0 ${-r * 0.2}Z`;
    const wheel = s("g", {}, Array.from({ length: 7 }, (_, i) => s("path", { d: blade, transform: `rotate(${(i * 360) / 7})` })));
    const el = s("g", { transform: `translate(${x} ${y})` }, s("circle", { class: "rim", r }), wheel, s("circle", { class: "hub", r: r * 0.2 }));
    const one = { wheel, key, rate: 0 };
    this.fans.push(one);
    this.updates.push(() => {
      const on = this.c.on(key) || this.c.value(speed) > 0;
      one.rate = on ? 60 + 4.8 * (this.c.value(speed) ?? 0) : 0; // degrees per second
      el.setAttribute("class", `fan ${on ? "on" : ""}`);
      wheel.setAttribute("transform", `rotate(${(this.angles.get(key) ?? 0).toFixed(1)})`);
    });
    return el;
  }

  coil([x, y], height, kind) {
    const top = y - height / 2, w = this.layout === TALL ? 26 : 34;
    const glow = s("rect", { class: `glow ${kind}`, x: x - w / 2, y: top, width: w, height, rx: 5 });
    const rows = Math.floor((height - 12) / 12);
    let d = `M${x - w / 2 + 7} ${top + 8}`;
    for (let i = 0; i < rows; i++) d += `h${i % 2 ? 14 - w : w - 14}${i < rows - 1 ? "v12" : ""}`;
    this.updates.push(() => {
      const key = kind === "heat" ? "heating" : "cooling";
      const output = this.c.value(`${key}_output`) ?? 0;
      // The valve may be open while the fan stands still.
      glow.style.opacity = output > 0 ? 0.2 + (0.6 * output) / 100 : 0;
    });
    return s("g", { class: `coil ${kind}` }, s("rect", { class: "part", x: x - w / 2, y: top, width: w, height, rx: 5 }), glow, s("path", { d }),
      s("circle", { cx: x, cy: y, r: 11 }), s("path", { class: "sign", d: kind === "heat" ? `M${x - 5} ${y}h10M${x} ${y - 5}v10` : `M${x - 5} ${y}h10` }));
  }

  filter([x, y], height) {
    const top = y - height / 2, n = Math.round(height / 22), step = (height - 8) / n;
    return s("g", { class: "filter" }, s("rect", { class: "part", x: x - 9, y: top, width: 18, height, rx: 4 }),
      s("path", { d: `M${x - 5} ${top + 4}${Array.from({ length: n }, (_, i) => `L${x + (i % 2 ? -5 : 5)} ${top + 4 + step * (i + 1)}`).join("")}` }));
  }

  // Open blades across a stream; the control does not report their position.
  louver([x, y], size, turn) {
    return s("g", { class: "louver", transform: `translate(${x} ${y}) rotate(${turn})` }, [-0.33, 0, 0.33].map((o) => s("path", { d: `M-9 ${o * size}h18` })));
  }

  damper(zone) {
    const [x, y, turn] = this.layout.dampers[zone], size = this.layout.duct;
    const blades = [-0.3, 0, 0.3].map((o) => s("path", { class: "blade", d: "M-9 0h18" }));
    this.updates.push(() => {
      const open = this.c.value(`zone_${zone}_damper`) ?? 0;
      blades.forEach((blade, i) => blade.style.setProperty("transform", `translateY(${(i - 1) * 0.3 * size}px) rotate(${90 - 0.9 * open}deg)`));
    });
    return s("g", { class: "damper", transform: `translate(${x} ${y}) rotate(${turn})` }, s("rect", { x: -13, y: -size / 2 - 4, width: 26, height: size + 8, rx: 5 }), blades);
  }

  arrows([[x0, y], [x1]]) {
    const head = (x, cls) => s("path", { class: `arrow ${cls}`, d: `M${x} ${y}l16 -17v34z` });
    return [head(x0 - 4, "waste"), head(x1 - 12, "used")];
  }

  // ── Values ──────────────────────────────────────────────────────────────
  active(zone) {
    const mode = this.c.raw(`zone_${zone}_zone_mode`);
    return mode !== null && mode !== "off";
  }

  update() {
    const names = JSON.stringify([this.p.system.entry_id, this.p.system.zones, this.p.locale]);
    if (this.built !== names) {
      this.build();
      this.built = names;
      if (this.root.isConnected) requestAnimationFrame(() => this.fit());
    }
    for (const update of this.updates) update();
    const { c } = this, zones = Object.keys(this.layout.rooms);
    const flow = c.on("supply_fan") ? c.value("supply_airflow") ?? 0 : 0;
    const wanted = Object.fromEntries(zones.map((zone) => [zone, this.active(zone) ? c.value(`zone_${zone}_supply_airflow_setpoint`) ?? 0 : 0]));
    const sum = Object.values(wanted).reduce((a, b) => a + b, 0);
    // How the air is shared is not measured; the setpoints stand in for it.
    this.flows = Object.fromEntries(zones.map((zone) => [`supply${zone}`, { total: flow, part: sum ? (flow * wanted[zone]) / sum : flow / zones.length }]));
    for (const zone of zones) {
      const part = c.value(`extract_airflow_zone_${zone}`) ?? 35 * (c.value(`extract_fan_speed_zone_${zone}`) ?? 0);
      this.flows[`extract${zone}`] = { total: part, part };
    }
    const heat = c.on("heating") ? 0.45 + (0.55 * (c.value("heating_output") ?? 0)) / 100 : 0;
    const warm = c.value("cooling_output") > 0 ? mix(COLD, ICE, 0.8) : mix(COLD, HOT, heat);
    this.colors = { supply: [COLD, warm], extract: [USED, WASTE] };
    this.dark = null;
    this.play();
  }

  // ── Motion ──────────────────────────────────────────────────────────────
  play() {
    if (this.frame || !this.layout || !this.canvas) return;
    this.last = null;
    this.frame = requestAnimationFrame((now) => this.step(now));
  }

  step(now) {
    this.frame = null;
    if (!this.root.isConnected || !this.visible) return;
    const dt = this.last === null || this.still.matches ? 0 : Math.min((now - this.last) / 1000, 0.1);
    this.last = now;
    for (const fan of this.fans) {
      if (!fan.rate) continue;
      const angle = ((this.angles.get(fan.key) ?? 0) + fan.rate * dt) % 360;
      this.angles.set(fan.key, angle);
      fan.wheel.setAttribute("transform", `rotate(${angle.toFixed(1)})`);
    }
    const busy = this.paint(dt);
    if (busy && !this.still.matches) this.frame = requestAnimationFrame((next) => this.step(next));
  }

  // Draw the air; false once nothing moves any more.
  paint(dt) {
    const ctx = this.canvas.getContext("2d"), L = this.layout;
    this.dark ??= (() => {
      const [r, g, b] = getComputedStyle(this.root).color.match(/[\d.]+/g).map(Number);
      return r + g + b > 382; // light text
    })();
    ctx.clearRect(0, 0, L.w, L.h);
    ctx.lineCap = "round";
    ctx.globalCompositeOperation = this.dark ? "lighter" : "source-over";
    const unit = L.w / (L === TALL ? 400 : 1000) * (L === TALL ? 0.7 : 1);
    let busy = this.fans.some((fan) => fan.rate);
    for (const [name, points] of Object.entries(this.streams)) {
      const { total, part } = this.flows[name];
      const list = this.particles.get(name) ?? [];
      this.particles.set(name, list);
      const share = Math.min(part / FULL_FLOW, 1.3), length = points.length - 2;
      const wanted = part > 0 ? Math.round(14 + share * (L === TALL ? 110 : 190)) : 0;
      const speed = (70 + 200 * Math.min(total / FULL_FLOW, 1.3)) * unit; // units per second
      const colors = this.colors[name.startsWith("supply") ? "supply" : "extract"];
      while (list.length < wanted) list.push({ at: Math.random() * length, side: Math.random() * 2 - 1, pace: 0.75 + Math.random() * 0.5, size: 0.8 + Math.random() * 1.5, seed: Math.random() * 6.3 });
      for (let i = list.length - 1; i >= 0; i--) {
        const one = list[i];
        one.at += (speed * one.pace * dt) / 4;
        if (one.at >= length) {
          if (list.length > wanted) {
            list.splice(i, 1);
            continue;
          }
          one.at %= length;
          one.side = Math.random() * 2 - 1;
        }
        const spot = (at) => {
          const [x, y, half, phase, nx, ny] = points[Math.max(0, Math.min(length, Math.floor(at)))];
          const off = (one.side * 0.85 + 0.15 * Math.sin(at / 9 + one.seed)) * half;
          return [x + nx * off, y + ny * off, phase];
        };
        const [x, y, phase] = spot(one.at);
        const [tx, ty] = spot(one.at - 2 - (speed * one.pace) / 45);
        const edge = Math.min(1, one.at / 10, (length - one.at) / 10);
        const [r, g, b] = mix(colors[0], colors[1], phase).map(Math.round);
        ctx.strokeStyle = `rgba(${r},${g},${b},${(edge * (this.dark ? 0.28 : 0.3)).toFixed(3)})`;
        ctx.lineWidth = one.size * 2.2 * unit;
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(x, y);
        ctx.stroke();
        ctx.fillStyle = `rgba(${r},${g},${b},${(edge * 0.9).toFixed(3)})`;
        ctx.beginPath();
        ctx.arc(x, y, one.size * 1.25 * unit, 0, 6.3);
        ctx.fill();
      }
      // A stopped stream blows out instead of vanishing.
      busy ||= list.length > 0;
      if (!part && dt === 0) list.length = 0;
    }
    return busy;
  }
}
