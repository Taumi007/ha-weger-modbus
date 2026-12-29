// Styles: only Home Assistant theme variables, in the look of ClimateMesh.
export const STYLE = `
:host {
  --cm-bg: var(--primary-background-color);
  --cm-card: var(--card-background-color, var(--ha-card-background, #fff));
  --cm-text: var(--primary-text-color);
  --cm-sub: var(--secondary-text-color);
  --cm-div: var(--divider-color);
  --cm-accent: var(--primary-color);
  --cm-raised: color-mix(in srgb, var(--cm-card) 88%, var(--cm-text) 12%);
  --cm-hover: color-mix(in srgb, var(--cm-card) 82%, var(--cm-text) 18%);
  --cm-sel: color-mix(in srgb, var(--cm-card) 75%, var(--cm-accent) 25%);
  --cm-heat: var(--state-climate-heat-color, #ff8100);
  --cm-cool: var(--state-climate-cool-color, #2b9af9);
  --cm-ok: var(--success-color, #43a047);
  --cm-warn: var(--warning-color, #ffa600);
  --s-supply: #2a7de1;
  --s-extract: #c98a00;
  --s-outdoor: #2e9d57;
  --s-zone1: #7b5cd6;
  --s-zone2: #d1568a;
  --cm-bad: var(--error-color, #db4437);
  display: flex; flex-direction: column; height: 100vh; height: 100dvh; overflow: hidden;
  background: var(--cm-bg); color: var(--cm-text);
  font-family: var(--paper-font-body1_-_font-family, Roboto, system-ui, sans-serif); font-size: 14px;
  -webkit-tap-highlight-color: transparent;
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
button { font: inherit; color: inherit; cursor: pointer; }
button:disabled { opacity: .5; cursor: default; }
button:focus-visible, input:focus-visible { outline: 2px solid var(--cm-accent); outline-offset: 1px; }
.ico { flex: none; --mdc-icon-size: 20px; display: inline-flex; }
.muted { color: var(--cm-sub); }
.small { font-size: 12px; }
.grow { flex: 1; min-width: 0; }
.empty { padding: 32px; color: var(--cm-sub); line-height: 1.5; }

header { flex: none; display: flex; align-items: center; gap: 8px; height: var(--header-height, 56px); padding: 0 8px; padding-left: max(8px, env(safe-area-inset-left));
  background: var(--app-header-background-color, var(--cm-card)); color: var(--app-header-text-color, var(--cm-text)); border-bottom: 1px solid var(--cm-div); }
.icon-btn { display: inline-flex; align-items: center; justify-content: center; width: 44px; height: 44px; border-radius: 50%; border: 0; background: transparent; flex: none; }
.icon-btn:hover { background: var(--cm-hover); }
.menu-btn { display: none; }
:host([narrow]) .menu-btn, :host([sidebar-hidden]) .menu-btn { display: inline-flex; }
.brand { display: flex; align-items: center; gap: 8px; font-size: 20px; padding-left: 8px; white-space: nowrap; }
.tabs { display: flex; align-self: stretch; margin-left: 8px; overflow-x: auto; scrollbar-width: none; }
.tabs::-webkit-scrollbar { display: none; }
.tab { flex: none; background: none; border: 0; border-bottom: 2px solid transparent; padding: 0 12px; min-width: 56px; opacity: .7; font-weight: 500; }
.tab.active { opacity: 1; border-bottom-color: currentColor; }
.tab .tico { display: none; --mdc-icon-size: 22px; }
.outdoor { display: inline-flex; align-items: center; gap: 4px; border: 0; background: none; min-height: 44px; padding: 0 12px; font-variant-numeric: tabular-nums; white-space: nowrap; }
@media (max-width: 760px) { .tab .tl { display: none; } .tab .tico { display: inline-flex; } .tab { min-width: 44px; padding: 0 9px; } }
:host([narrow]) .brand { display: none; }
:host([narrow]) header { gap: 2px; }
:host([narrow]) .tabs { margin-left: 0; flex: 1; justify-content: space-between; }
:host([narrow]) .tab { min-width: 0; flex: 1 1 0; padding: 0; }
:host([narrow]) header > .grow { display: none; }
:host([narrow]) .outdoor { padding: 0 4px; }

main { flex: 1; min-height: 0; position: relative; }
.view { container-type: inline-size; position: absolute; inset: 0; overflow-y: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch;
  padding: 16px max(16px, env(safe-area-inset-right)) calc(24px + env(safe-area-inset-bottom)) max(16px, env(safe-area-inset-left)); }
.summary { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }
.chip { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-height: 32px; padding: 0 12px; border-radius: 22px; border: 1px solid var(--cm-div); background: var(--cm-card); font-size: 13px; font-weight: 500; }
.chip.act { min-height: 44px; color: var(--cm-accent); }
.chip.heat { color: var(--cm-heat); }
.chip.cool { color: var(--cm-cool); }
.chip.ok .ico { color: var(--cm-ok); }
.chip.warn { color: var(--cm-warn); }
.chip.bad { color: var(--cm-bad); border-color: var(--cm-bad); }
.chip.active, .chip.primary { background: var(--cm-sel); color: var(--cm-accent); border-color: var(--cm-accent); }
.floor { margin-top: 16px; }
.floor > h2 { margin: 0 0 8px 4px; font-size: 13px; font-weight: 500; color: var(--cm-sub); text-transform: uppercase; letter-spacing: .6px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 12px; }
.cards { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(340px, 100%), 1fr)); gap: 12px; align-items: start; }
.tile, .card { position: relative; border: 1px solid var(--cm-div); border-radius: var(--ha-card-border-radius, 12px); background: var(--cm-card); }
.tile { display: flex; flex-direction: column; gap: 8px; text-align: left; padding: 12px 14px 12px 16px; min-height: 120px; overflow: hidden; }
.tile::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; width: 4px; background: var(--edge, transparent); }
.tile:hover { border-color: var(--cm-sub); }
.tile.heating { --edge: var(--cm-heat); }
.tile.alert { --edge: var(--cm-bad); }
.tile .top { display: flex; align-items: center; gap: 8px; color: var(--cm-sub); }
.tile.heating .top .ico { color: var(--cm-heat); }
.tile .name { flex: 1; font-weight: 600; font-size: 15px; color: var(--cm-text); }
.tile .temps { display: flex; align-items: baseline; gap: 8px; }
.big { font-size: 28px; font-weight: 600; font-variant-numeric: tabular-nums; line-height: 1.1; }
.tile .target { color: var(--cm-sub); font-variant-numeric: tabular-nums; }
.badges { display: flex; flex-wrap: wrap; gap: 6px 12px; color: var(--cm-sub); font-size: 12px; }
.badge { display: inline-flex; align-items: center; gap: 3px; --mdc-icon-size: 16px; }
.card { display: flex; flex-direction: column; gap: 10px; padding: 14px 16px; }
.card.wide { grid-column: 1 / -1; }
.card h3 { margin: 0; font-size: 12px; font-weight: 500; color: var(--cm-sub); text-transform: uppercase; letter-spacing: .6px; }
.card .headrow { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.hint { margin: 0; font-size: 12px; line-height: 1.45; color: var(--cm-sub); }
.hint.warnline { color: var(--cm-warn); }
.st-kv { display: flex; justify-content: space-between; gap: 12px; width: 100%; padding: 6px 0; min-height: 36px; align-items: center; text-align: left; border: 0; border-bottom: 1px solid var(--cm-div); background: none; }
.st-kv:last-child { border-bottom: none; }
.st-kv .k { color: var(--cm-sub); }
.st-kv .v { font-weight: 500; text-align: right; font-variant-numeric: tabular-nums; }
.plot { position: relative; }
.plot svg { display: block; width: 100%; height: auto; touch-action: pan-y; }
.plot text { font-size: 10px; fill: var(--cm-sub); font-variant-numeric: tabular-nums; }
.plot .axis { stroke: var(--cm-div); stroke-width: 1; }
.plot .cross { stroke: var(--cm-sub); stroke-width: 1; }
.plot .line { fill: none; stroke: var(--sc); stroke-width: 2; stroke-linejoin: round; }
.plot .line.s-target { stroke-width: 1.5; stroke-dasharray: 4 3; }
.plot .bar { fill: var(--sc); }
.legend { display: flex; flex-wrap: wrap; gap: 4px 14px; margin-bottom: 8px; font-size: 12px; color: var(--cm-sub); }
.legend span, .tip span { display: inline-flex; align-items: center; gap: 6px; }
.key { width: 14px; border-top: 3px solid var(--sc); }
.key.s-target { border-top-style: dashed; }
.tip { position: absolute; top: 0; z-index: 1; display: flex; flex-direction: column; gap: 2px; padding: 6px 10px; border: 1px solid var(--cm-div); border-radius: 8px; background: var(--cm-card); color: var(--cm-sub); font-size: 12px; white-space: nowrap; pointer-events: none; }
.tip b { font-weight: 500; }
.tip strong { color: var(--cm-text); }
.plot .line.wide { stroke-width: 6; opacity: .45; }
.s-supply { --sc: var(--s-supply); }
.s-extract { --sc: var(--s-extract); }
.s-outdoor { --sc: var(--s-outdoor); }
.s-heat { --sc: var(--cm-heat); }
.s-zone1 { --sc: var(--s-zone1); }
.s-zone2 { --sc: var(--s-zone2); }
.s-target { --sc: var(--cm-sub); }
.s-none { --sc: transparent; }
.ranges { display: flex; }
.ranges .segment { flex: 0 1 340px; }
.stepper { display: flex; align-items: center; gap: 8px; }
.stepper .lbl { flex: 1; min-width: 0; color: var(--cm-sub); }
.stepper .val { min-width: 78px; text-align: center; font-size: 20px; font-weight: 600; font-variant-numeric: tabular-nums; }
.stepper .val.pending { opacity: .6; }
.stepper .icon-btn { border: 1px solid var(--cm-div); background: var(--cm-raised); }
.segment { display: grid; grid-auto-flow: column; grid-auto-columns: 1fr; border: 1px solid var(--cm-div); border-radius: 12px; overflow: hidden; }
.segment.many { display: flex; flex-wrap: wrap; gap: 1px; background: var(--cm-div); }
.segment.many button { flex: 1 1 130px; }
.segment button { min-height: 44px; padding: 4px 6px; border: 0; background: var(--cm-card); font-size: 13px; font-weight: 500; line-height: 1.2; }
.segment button.active { background: var(--cm-sel); color: var(--cm-accent); }
.segment.pending { opacity: .6; }
.segment button:disabled, .stepper .icon-btn:disabled { opacity: .45; }
.steps { display: flex; flex-direction: column; gap: 8px; }
.steps h4 { margin: 6px 0 0; font-size: 12px; font-weight: 500; color: var(--cm-sub); }
.chip.lock { cursor: pointer; }
.cards.two { grid-template-columns: repeat(auto-fit, minmax(min(420px, 100%), 1fr)); }
.alertcard { border-color: var(--cm-bad); flex-direction: row; gap: 12px; margin-top: 8px; }
.alertcard .ico { color: var(--cm-bad); --mdc-icon-size: 28px; }
.alertcard b { display: block; margin-bottom: 4px; }
.air { margin-top: 8px; padding: 16px; }
.scheme { position: relative; width: 100%; max-width: 1240px; margin: 0 auto; }
.scheme svg { display: block; width: 100%; height: auto; }
.scheme canvas, .scheme .over { position: absolute; inset: 0; width: 100%; height: 100%; }
.scheme canvas { pointer-events: none; }
.scheme path { fill: none; }
.scheme .dw { stroke: color-mix(in srgb, var(--cm-card) 60%, var(--cm-sub)); stroke-linejoin: round; }
.scheme .di { stroke: var(--cm-bg); stroke-linejoin: round; }
.scheme .casing { fill: url(#metal); stroke: color-mix(in srgb, var(--cm-card) 45%, var(--cm-sub)); stroke-width: 2.5; }
.scheme .m1 { stop-color: color-mix(in srgb, var(--cm-bg) 94%, var(--cm-text)); }
.scheme .m2 { stop-color: var(--cm-bg); }
.scheme .part { fill: color-mix(in srgb, var(--cm-card) 86%, var(--cm-text)); stroke: color-mix(in srgb, var(--cm-card) 60%, var(--cm-sub)); }
.scheme .filter path, .scheme .louver path { stroke: var(--cm-sub); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
.scheme .louver path { stroke-width: 3; opacity: .7; }
.scheme .coil path { stroke: color-mix(in srgb, #b87333 80%, var(--cm-text)); stroke-width: 2; stroke-linejoin: round; }
.scheme .coil circle { fill: var(--cm-text); }
.scheme .coil .sign { stroke: var(--cm-card); stroke-width: 2.5; stroke-linecap: round; }
.scheme .glow { opacity: 0; transition: opacity 1.5s; }
.scheme .glow.heat { fill: var(--cm-heat); filter: drop-shadow(0 0 10px var(--cm-heat)); }
.scheme .glow.cool { fill: var(--cm-cool); filter: drop-shadow(0 0 10px var(--cm-cool)); }
.scheme .rim { fill: color-mix(in srgb, var(--cm-card) 80%, var(--cm-text)); stroke: var(--cm-sub); stroke-width: 2; }
.scheme .fan path { fill: var(--cm-sub); }
.scheme .hub { fill: var(--cm-card); stroke: var(--cm-sub); stroke-width: 2; }
.scheme .fan.on .rim { stroke: var(--cm-ok); }
.scheme .fan.on .hub { fill: var(--cm-ok); }
.scheme .damper rect { fill: none; stroke: var(--cm-sub); stroke-width: 1.5; }
.scheme .blade { stroke: var(--cm-text); stroke-width: 3; stroke-linecap: round; transition: transform 1.5s; }
.scheme .arrow { stroke: none; }
.scheme .arrow.waste { fill: rgb(178, 92, 70); }
.scheme .arrow.used { fill: rgb(226, 166, 30); }
.scheme text { fill: var(--cm-text); font-size: 14px; font-weight: 500; font-variant-numeric: tabular-nums; }
.scheme .lb { fill: var(--cm-sub); font-size: 13px; font-weight: 400; }
.scheme .title { font-size: 15px; font-weight: 600; }
.scheme .mode { font-size: 19px; font-weight: 600; }
.scheme [role=button] { cursor: pointer; outline: none; }
.scheme .chipv rect, .scheme .room rect { fill: var(--cm-card); stroke: var(--cm-div); stroke-width: 1.2; }
.scheme .chipv.plain rect { stroke: none; fill: transparent; }
.scheme .chipv.strong text { font-size: 18px; font-weight: 600; }
.scheme .chipv:hover rect, .scheme .room:hover rect { stroke: var(--cm-sub); }
.scheme [role=button]:focus-visible rect { stroke: var(--cm-accent); stroke-width: 2.5; }
.scheme .room.on rect { stroke: var(--s-supply); stroke-width: 2; }
.scheme .chipv.bad rect { stroke: var(--cm-bad); }
.scheme .chipv.bad text { fill: var(--cm-bad); }
.scheme .chipv.warn rect { stroke: var(--cm-warn); }
.scheme .chipv.heat rect { stroke: var(--cm-heat); }
.scheme .chipv.cool rect { stroke: var(--cm-cool); }
@media (prefers-reduced-motion: reduce) { .scheme .glow, .scheme .blade { transition: none; } }

.tile.running { --edge: var(--s-supply); }
.tile.running .top .ico { color: var(--s-supply); }
.badge.warn { color: var(--cm-warn); }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th { padding: 6px 0; font-size: 12px; font-weight: 500; color: var(--cm-sub); text-align: right; }
td { padding: 9px 0; border-top: 1px solid var(--cm-div); text-align: right; font-weight: 500; }
th:first-child, td:first-child { text-align: left; font-weight: 400; }
tr.now td { color: var(--cm-accent); font-weight: 600; }
`;
