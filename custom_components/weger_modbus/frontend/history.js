// The last day for the charts, from the recorder's statistics.
const MAX_AGE = 5 * 60 * 1000;
const DAY = 24 * 60 * 60 * 1000;

const KEYS = [
  "supply_airflow", "airflow_setpoint", "extract_airflow_zone_2", "supply_pressure", "supply_pressure_setpoint",
  "supply_fan_speed", "extract_fan_speed_zone_2", "heating_output", "zone_1_damper", "zone_2_damper",
  "outdoor_air_temperature", "supply_air_temperature", "extract_air_temperature",
];

export class History {
  constructor(panel) {
    this.p = panel;
    this.data = {};
    this.loaded = null;
  }

  // [[ms, value]] of a key, undefined while nothing is known.
  get(key) {
    return this.data[this.p.system.entities[key]];
  }

  async load() {
    const { system, hass } = this.p;
    const ids = KEYS.map((key) => system.entities[key]).filter(Boolean);
    const wanted = ids.join();
    if (!ids.length || (this.loaded?.wanted === wanted && Date.now() - this.loaded.when < MAX_AGE)) return;
    this.loaded = { wanted, when: Date.now() };
    try {
      const result = await hass.callWS({
        type: "recorder/statistics_during_period", start_time: new Date(Date.now() - DAY).toISOString(),
        statistic_ids: ids, period: "5minute", types: ["mean"],
      });
      this.data = Object.fromEntries(Object.entries(result).map(([id, rows]) => [id,
        rows.filter((row) => typeof row.mean === "number").map((row) => [new Date(row.start).getTime(), row.mean])]));
      this.p.update();
    } catch {
      // Without the recorder there are no charts; everything else works.
    }
  }
}
