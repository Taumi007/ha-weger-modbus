// Small charts as SVG. Colours come from the style sheet, text is never markup.
import { h } from "./util.js";

const NS = "http://www.w3.org/2000/svg";

export function s(tag, props = {}, ...children) {
  const el = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(props)) {
    if (v === undefined || v === null || v === false) continue;
    if (typeof v === "function") el.addEventListener(k.slice(2).toLowerCase(), v);
    else el.setAttribute(k, v);
  }
  for (const c of children.flat(Infinity)) if (c !== null && c !== undefined && c !== false) el.append(c);
  return el;
}

// Break the line where nothing was recorded for a while.
function path(points, x, y, gap) {
  let last = null;
  return points.map(([time, value]) => {
    const start = last === null || time - last > gap;
    last = time;
    return `${start ? "M" : "L"}${x(time).toFixed(1)},${y(value).toFixed(1)}`;
  }).join("");
}

const GAP = 30 * 60 * 1000;

function legend(series) {
  return h("div", { class: "legend" }, series.map(({ name, cls }) => h("span", {}, h("i", { class: `key ${cls}` }), name)));
}

// One readout for all series at the pointer.
function hover(svg, tip, line, width, pick) {
  const move = (e) => {
    const box = svg.getBoundingClientRect();
    const hit = pick(((e.clientX - box.left) / box.width) * width);
    if (!hit) return;
    tip.replaceChildren(h("b", {}, hit.title), ...hit.rows.map((r) => h("span", {}, h("i", { class: `key ${r.cls}` }), h("strong", {}, r.value), ` ${r.name}`)));
    tip.hidden = false;
    const share = hit.x / width;
    const at = share * box.width;
    const left = share > 0.5 ? at - tip.offsetWidth - 8 : at + 8;
    tip.style.left = `${Math.max(0, Math.min(left, box.width - tip.offsetWidth))}px`;
    line.setAttribute("x1", hit.x);
    line.setAttribute("x2", hit.x);
    line.removeAttribute("visibility");
  };
  const leave = () => {
    tip.hidden = true;
    line.setAttribute("visibility", "hidden");
  };
  svg.addEventListener("pointermove", move);
  svg.addEventListener("pointerdown", move);
  svg.addEventListener("pointerleave", leave);
}

const [W, H, LEFT, RIGHT, TOP, BOTTOM] = [420, 180, 44, 8, 8, 20];

function scale(low, high) {
  const step = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000].find((v) => (high - low) / v <= 5) ?? 5000;
  const from = Math.floor(low / step) * step;
  const to = Math.max(from + step, Math.ceil(high / step) * step);
  const ticks = [];
  for (let v = from; v <= to; v += step) ticks.push(v);
  return { ticks, y: (v) => TOP + ((to - v) / (to - from)) * (H - TOP - BOTTOM) };
}

const grid = (ticks, y, label) => ticks.map((v) => [s("line", { class: "axis", x1: LEFT, x2: W - RIGHT, y1: y(v), y2: y(v) }), s("text", { x: LEFT - 5, y: y(v) + 3, "text-anchor": "end" }, label(v))]);

function frame(series, svg, line, pick) {
  const tip = h("div", { class: "tip", hidden: true });
  hover(svg, tip, line, W, pick);
  return h("div", { class: "chart" }, legend(series), h("div", { class: "plot" }, svg, tip));
}

// Values of the last day. series: [{name, cls, points: [[ms, value]]}]
export function lines(all, { number, locale, unit, digits = 0, zero = true }) {
  const series = all.filter((one) => one.points?.length > 1);
  if (!series.length) return null;
  const values = series.flatMap((one) => one.points.map((p) => p[1]));
  const times = [...new Set(series.flatMap((one) => one.points.map((p) => p[0])))].sort((a, b) => a - b);
  const [from, to] = [times[0], times.at(-1)];
  const { ticks, y } = scale(zero ? 0 : Math.min(...values), Math.max(...values));
  const x = (time) => LEFT + ((time - from) / (to - from || 1)) * (W - LEFT - RIGHT);
  const clock = (time) => new Date(time).toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
  const hours = [];
  const first = new Date(from);
  first.setMinutes(0, 0, 0);
  for (let time = first.getTime(); time <= to; time += 3600000) if (time >= from && new Date(time).getHours() % 6 === 0) hours.push(time);
  const line = s("line", { class: "cross", y1: TOP, y2: H - BOTTOM, visibility: "hidden" });
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": series.map((one) => one.name).join(", ") },
    grid(ticks, y, (v) => number(v, 0)),
    hours.map((time) => s("text", { x: x(time), y: H - 5, "text-anchor": x(time) > W - 30 ? "end" : "middle" }, clock(time))),
    series.map((one) => s("path", { class: `line ${one.cls}`, d: path(one.points, x, y, GAP) })), line);
  return frame(series, svg, line, (px) => {
    const wanted = from + ((px - LEFT) / (W - LEFT - RIGHT)) * (to - from);
    const time = times.reduce((best, t) => (Math.abs(t - wanted) < Math.abs(best - wanted) ? t : best));
    const rows = series.map((one) => ({ ...one, hit: one.points.find((p) => p[0] === time) })).filter((one) => one.hit);
    return { x: x(time), title: clock(time), rows: rows.map((one) => ({ name: one.name, cls: one.cls, value: `${number(one.hit[1], digits)} ${unit}` })) };
  });
}
