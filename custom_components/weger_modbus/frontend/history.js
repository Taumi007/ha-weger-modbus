// Charts from the recorder's statistics: values of a day, week or month, heat per day.
const MAX_AGE = 5 * 60 * 1000;
const DAY = 24 * 60 * 60 * 1000;

export const RANGES = { day: 1, week: 7, month: 30 };
const HEAT_DAYS = 14;

const KEYS = [
  "supply_airflow", "airflow_setpoint", "extract_airflow_zone_2", "supply_pressure", "supply_pressure_setpoint",
  "supply_fan_speed", "extract_fan_speed_zone_2", "heating_output", "zone_1_damper", "zone_2_damper",
  "outdoor_air_temperature", "supply_air_temperature", "extract_air_temperature",
  "zone_1_heat_power", "zone_2_heat_power",
];
const HEAT = ["zone_1_heat_energy", "zone_2_heat_energy"];

export class History {
  constructor(panel) {
    this.p = panel;
    this.range = "day";
    this.data = {};
    this.loaded = {};
  }

  // [[ms, value]] of a key, undefined while nothing is known.
  get(key, range = "day") {
    return this.data[range]?.[this.p.system.entities[key]];
  }

  choose(range) {
    this.range = range;
    this.p.update();
    this.load();
  }

  async load() {
    await Promise.all([...new Set(["day", this.range])].map((range) => this.fetch(range, KEYS, {
      start_time: new Date(Date.now() - RANGES[range] * DAY), period: range === "day" ? "5minute" : "hour", types: ["mean"],
    })));
    const start = new Date();
    start.setHours(0, 0, 0, 0);
    start.setDate(start.getDate() - HEAT_DAYS + 1);
    await this.fetch("heat", HEAT, { start_time: start, period: "day", types: ["change"], units: { energy: "kWh" } });
  }

  async fetch(name, keys, request) {
    const { system, hass } = this.p;
    const ids = keys.map((key) => system.entities[key]).filter(Boolean);
    const wanted = ids.join();
    if (!ids.length || (this.loaded[name]?.wanted === wanted && Date.now() - this.loaded[name].when < MAX_AGE)) return;
    this.loaded[name] = { wanted, when: Date.now() };
    try {
      const result = await hass.callWS({ type: "recorder/statistics_during_period", statistic_ids: ids, ...request, start_time: request.start_time.toISOString() });
      const [type] = request.types;
      this.data[name] = Object.fromEntries(Object.entries(result).map(([id, rows]) => [id,
        rows.filter((row) => typeof row[type] === "number").map((row) => [new Date(row.start).getTime(), row[type]])]));
      this.p.update();
    } catch {
      // Without the recorder there are no charts; everything else works.
    }
  }
}
