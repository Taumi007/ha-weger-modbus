// Texts of the panel. Names of entities and their states come from the
// integration's translations.
const DE = {
  tabs: { overview: "Übersicht", zones: "Zonen", trends: "Verlauf", service: "Technik" },
  title: "Lüftung", loading: "Lädt …", load_failed: "Laden fehlgeschlagen", no_system: "Keine Weger-Anlage eingerichtet.", menu: "Menü",
  offline: "Die Anlage antwortet nicht", running: "In Betrieb", idle: "Ventilatoren aus", heating: "Heizt",
  scheme: "Schema der Anlage", outdoor: "Außenluft", heater: "Heizung", cooler: "Kühlung", supply_fan: "Zuluftventilator", extract: "Abluft",
  setpoint: "Soll", supply: "Zuluft", pressure: "Druck", speed: "Drehzahl", damper: "Klappe", off: "Aus", output: "Leistung", target: (v) => `Zuluft-Soll ${v}`,
  too_high: "Luftmenge viel zu hoch",
  too_high_text: (flow, target, factor) => `Die Anlage fördert ${flow}, die Zonen fordern ${target} an (das ${factor}-Fache). Der Ventilator regelt auf Druck; meist drosselt eine Klappe nicht oder ein Kanal ist offen.`,
  damper_open: "Zone aus, Klappe nicht zu",
  live: "Aktuell", choose: "Betriebsart wählen", airflows: "Luftmengen je Betriebsart", mode: "Betriebsart",
  modes: { eco: "Eco", comfort: "Comfort", standby: "Standby", night_cooling: "Nachtkühlung" },
  schedule: "Schaltuhr", by: "durch",
  airflow_chart: "Luftmenge in m³/h", pressure_chart: "Zuluftdruck in Pa", speed_chart: "Ventilatoren und Heizung in %", damper_chart: "Zuluftklappen in %", temperature_chart: "Temperaturen in °C",
  no_history: "Noch keine Aufzeichnung. Das Diagramm erscheint nach einigen Minuten.",
  last_day: "Letzte 24 Stunden",
  unit: "Anlage", temperatures: "Raumtemperaturen je Betriebsart", heat: "Heizen", cool: "Kühlen", pressures: "Druck je Betriebsart",
  limits: (a, b) => `Die Zuluft bleibt zwischen ${a} und ${b}.`,
  locked: "Nur lesen", unlocked: "Änderungen erlaubt",
  locked_hint: "„Nur lesen“ ist an. Zum Ändern oben auf „Nur lesen“ tippen und den Schalter ausschalten.",
  unlocked_hint: "Änderungen gelten sofort und werden in der Anlage gespeichert, wie am Display.",
  mode_hint: "Auto: Schaltuhr und Fernschalter entscheiden. Eine feste Betriebsart gilt, bis wieder Auto gewählt wird.",
  shared_hint: "Diese Temperaturen gelten für beide Zonen.", version: "Software der Steuerung",
};

const EN = {
  tabs: { overview: "Overview", zones: "Zones", trends: "Trends", service: "Service" },
  title: "Ventilation", loading: "Loading …", load_failed: "Loading failed", no_system: "No Weger unit is set up.", menu: "Menu",
  offline: "The unit does not answer", running: "Running", idle: "Fans off", heating: "Heating",
  scheme: "Diagram of the unit", outdoor: "Outdoor air", heater: "Heating", cooler: "Cooling", supply_fan: "Supply fan", extract: "Extract air",
  setpoint: "Target", supply: "Supply air", pressure: "Pressure", speed: "Speed", damper: "Damper", off: "Off", output: "Output", target: (v) => `Supply target ${v}`,
  too_high: "Airflow far too high",
  too_high_text: (flow, target, factor) => `The unit supplies ${flow}, the zones ask for ${target} (${factor} times as much). The fan holds a pressure; usually a damper does not throttle or a duct is open.`,
  damper_open: "Zone off, damper not closed",
  live: "Current", choose: "Choose a mode", airflows: "Airflow by mode", mode: "Mode",
  modes: { eco: "Eco", comfort: "Comfort", standby: "Standby", night_cooling: "Night cooling" },
  schedule: "Schedule", by: "by",
  airflow_chart: "Airflow in m³/h", pressure_chart: "Supply pressure in Pa", speed_chart: "Fans and heating in %", damper_chart: "Supply dampers in %", temperature_chart: "Temperatures in °C",
  no_history: "Nothing recorded yet. The chart appears after some minutes.",
  last_day: "Last 24 hours",
  unit: "Unit", temperatures: "Room temperatures by mode", heat: "Heating", cool: "Cooling", pressures: "Pressure by mode",
  limits: (a, b) => `The supply air stays between ${a} and ${b}.`,
  locked: "Read only", unlocked: "Changes allowed",
  locked_hint: "“Read only” is on. To change something, tap “Read only” at the top and switch it off.",
  unlocked_hint: "Changes apply at once and are stored in the unit, as at its display.",
  mode_hint: "Auto: schedule and remote switch decide. A fixed mode stays until Auto is chosen again.",
  shared_hint: "These temperatures apply to both zones.", version: "Software of the control",
};

export function texts(hass) {
  return (hass?.locale?.language ?? hass?.language ?? "en").startsWith("de") ? DE : EN;
}
