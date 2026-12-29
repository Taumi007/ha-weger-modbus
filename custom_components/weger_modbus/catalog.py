"""The registers of an Imperia 51 control worth an entity. Pure Python.

Weger publishes no list. The addresses were found on one AL66 with two
zones by comparing registers with the display; addresses count from 0.
Points with ``enabled=False`` follow from the layout of the blocks around them
or were not compared with the display yet.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum
from typing import Any


class Table(StrEnum):
    """The two register types."""

    INPUT = "input"
    HOLDING = "holding"


class Kind(StrEnum):
    """How a register is shown."""

    TEMPERATURE = "temperature"
    PERCENT = "percent"
    AIRFLOW = "airflow"
    PRESSURE = "pressure"
    MODE = "mode"
    SOURCE = "source"
    RUNNING = "running"


MODES = {
    0: "off",
    1: "eco",
    2: "comfort",
    3: "standby",
    4: "night_cooling",
    5: "auto",
}
"""3 follows the order on the display, the others were seen."""

SOURCES = {9: "panel", 12: "remote_switch", 14: "schedule"}
"""What decides about a mode, as in the bottom line of the display."""

SELECTABLE = ["auto", "comfort", "eco", "off"]
"""Modes that may be set. The codes of the others are not proven."""

TEMPERATURE_LIMITS = (15.0, 30.0, 0.5)
AIRFLOW_LIMITS = (0, 3000, 50)
"""Minimum, maximum and step of the settings."""

RUNNING_BIT = 0x0008

ZONES = {1: 2000, 2: 2500}
"""Zones and the start of their registers."""


@dataclass(frozen=True)
class Point:
    """One value."""

    key: str
    table: Table
    address: int
    kind: Kind
    zone: int | None = None
    enabled: bool = True
    diagnostic: bool = False
    limits: tuple[float, float, float] | None = None
    """Set for a number that may be changed."""
    selectable: bool = False
    """Set for a mode that may be changed."""

    @property
    def writable(self) -> bool:
        """Return whether the value may be changed."""
        return bool(self.limits or self.selectable)

    @property
    def name_key(self) -> str:
        """Return the translation key; both zones share their names."""
        return self.key.removeprefix(f"zone_{self.zone}_")


def _unit() -> Iterable[Point]:
    i, h = Table.INPUT, Table.HOLDING
    yield Point("outdoor_air_temperature", i, 29, Kind.TEMPERATURE)
    yield Point("supply_air_temperature", i, 31, Kind.TEMPERATURE)
    yield Point("extract_air_temperature", i, 33, Kind.TEMPERATURE)
    yield Point("zones_mode", i, 160, Kind.MODE, enabled=False)
    yield Point("mode", i, 162, Kind.MODE)
    yield Point("supply_pressure_setpoint", i, 189, Kind.PRESSURE, diagnostic=True)
    yield Point("supply_airflow", i, 202, Kind.AIRFLOW)
    yield Point("supply_pressure", i, 205, Kind.PRESSURE)
    yield Point("supply_fan", i, 207, Kind.RUNNING)
    yield Point("supply_fan_speed", i, 208, Kind.PERCENT)
    yield Point("extract_airflow_zone_2", i, 282, Kind.AIRFLOW)
    yield Point("extract_fan_zone_2", i, 287, Kind.RUNNING)
    yield Point("extract_fan_speed_zone_2", i, 288, Kind.PERCENT)
    yield Point("extract_fan_zone_1", i, 307, Kind.RUNNING)
    yield Point("extract_fan_speed_zone_1", i, 308, Kind.PERCENT)
    yield Point("heating_setpoint", i, 403, Kind.TEMPERATURE)
    yield Point("cooling_setpoint", i, 404, Kind.TEMPERATURE)
    yield Point("supply_heating_setpoint", i, 405, Kind.TEMPERATURE, enabled=False)
    yield Point("supply_cooling_setpoint", i, 406, Kind.TEMPERATURE, enabled=False)
    yield Point("heating", i, 505, Kind.RUNNING)
    yield Point("heating_output", i, 506, Kind.PERCENT)
    yield Point("cooling", i, 544, Kind.RUNNING, enabled=False)
    yield Point("cooling_output", i, 545, Kind.PERCENT, enabled=False)
    yield Point("local_mode", h, 159, Kind.MODE, diagnostic=True)
    for address, name, kind in (
        (189, "pressure_eco", Kind.PRESSURE),
        (191, "pressure_comfort", Kind.PRESSURE),
        (193, "pressure_standby", Kind.PRESSURE),
        (195, "pressure_night_cooling", Kind.PRESSURE),
        (409, "supply_temperature_min", Kind.TEMPERATURE),
        (410, "supply_temperature_max", Kind.TEMPERATURE),
    ):
        yield Point(name, h, address, kind, enabled=False, diagnostic=True)
    for address, name in (
        (411, "heating_eco"),
        (412, "cooling_eco"),
        (413, "heating_comfort"),
        (414, "cooling_comfort"),
        (415, "heating_standby"),
        (416, "cooling_standby"),
    ):
        yield Point(name, h, address, Kind.TEMPERATURE, limits=TEMPERATURE_LIMITS)


def _zone(zone: int) -> Iterable[Point]:
    base = ZONES[zone]

    def point(name: str, table: Table, offset: int, kind: Kind, **more: Any) -> Point:
        return Point(f"zone_{zone}_{name}", table, base + offset, kind, zone, **more)

    i, h = Table.INPUT, Table.HOLDING
    yield point("schedule_mode", i, 80, Kind.MODE)
    yield point("zone_mode", i, 81, Kind.MODE)
    yield point("mode_source", i, 83, Kind.SOURCE, diagnostic=True)
    yield point("supply_airflow_setpoint", i, 99, Kind.AIRFLOW)
    yield point("damper", i, 122, Kind.PERCENT)
    yield point("local_mode", h, 79, Kind.MODE, selectable=True)
    levels = ("eco", "comfort", "standby", "night_cooling")
    for index, level in enumerate(levels):
        yield point(
            f"supply_airflow_{level}",
            h,
            99 + 2 * index,
            Kind.AIRFLOW,
            limits=AIRFLOW_LIMITS,
        )
    if zone == 2:  # Zone 1 has 100 here while off: no airflow, unit unknown.
        yield point("extract_airflow_setpoint", i, 101, Kind.AIRFLOW)
        for index, level in enumerate(levels):
            yield point(
                f"extract_airflow_{level}",
                h,
                109 + 2 * index,
                Kind.AIRFLOW,
                limits=AIRFLOW_LIMITS,
            )


POINTS: dict[str, Point] = {
    point.key: point
    for points in (_unit(), *(_zone(zone) for zone in ZONES))
    for point in points
}

MAX_BLOCK = 100
MAX_GAP = 25


def plan_blocks(points: Iterable[Point]) -> list[tuple[Table, int, int]]:
    """Return few requests (table, address, count) that cover the points."""
    blocks: list[tuple[Table, int, int]] = []
    for table, address in sorted({(p.table, p.address) for p in points}):
        if blocks:
            last, start, count = blocks[-1]
            near = address - (start + count) < MAX_GAP
            if last is table and near and address - start < MAX_BLOCK:
                blocks[-1] = (table, start, address - start + 1)
                continue
        blocks.append((table, address, 1))
    return blocks


def decode(point: Point, word: int) -> float | int | str | bool | None:
    """Return the value of a register."""
    match point.kind:
        case Kind.TEMPERATURE:
            return (word - 0x10000 if word & 0x8000 else word) / 10
        case Kind.PERCENT:
            return word / 10
        case Kind.MODE:
            return MODES.get(word)
        case Kind.SOURCE:
            return SOURCES.get(word)
        case Kind.RUNNING:
            return bool(word & RUNNING_BIT)
        case _:
            return word


def encode(point: Point, value: float | str) -> int:
    """Return the word for a new value; ValueError if it is not allowed."""
    if point.selectable:
        if value not in SELECTABLE:
            raise ValueError(value)
        return next(code for code, mode in MODES.items() if mode == value)
    if not point.limits or not point.limits[0] <= float(value) <= point.limits[1]:
        raise ValueError(value)
    return round(float(value) * (10 if point.kind is Kind.TEMPERATURE else 1))


VERSION = (1239, 8)
PROJECT = (1249, 8)
"""Texts in the holding registers: address and count."""
SERIAL = 1201
"""Input register."""


def decode_text(words: Sequence[int]) -> str:
    """Return a text; the first character is in the low byte."""
    raw = b"".join(word.to_bytes(2, "little") for word in words)
    return raw.split(b"\0")[0].decode("latin-1").strip()


AIRFLOW_FACTOR = 1.5
AIRFLOW_SECONDS = 120


class AirflowWatch:
    """Notices that much more air is supplied than the zones ask for.

    The supply fan holds a pressure and the dampers of the zones limit the
    airflow. If they do not move, the fan speeds up far beyond the setpoint.
    """

    def __init__(self) -> None:
        """Initialize."""
        self._since: float | None = None

    def update(self, values: Mapping[str, object], now: float) -> bool:
        """Return whether the airflow has been far too high for a while."""
        wanted = total_setpoint(values)
        flow = values["supply_airflow"]
        if not wanted or flow <= wanted * AIRFLOW_FACTOR:  # type: ignore[operator]
            self._since = None
            return False
        if self._since is None:
            self._since = now
        return now - self._since >= AIRFLOW_SECONDS


AIR_HEAT = 0.34
"""Wh that warm 1 m³ of air by 1 K."""


def heat_power(values: Mapping[str, object]) -> dict[int, int]:
    """Return the heat in W that the heater gives to the air of each zone.

    Calculated from the airflow and the temperatures before and after the unit.
    The air of a single zone is not measured, so the setpoints divide the heat.
    """
    wanted = total_setpoint(values)
    if not values["heating"] or not wanted:
        return dict.fromkeys(ZONES, 0)
    rise = values["supply_air_temperature"] - values["outdoor_air_temperature"]  # type: ignore[operator]
    total = max(0.0, AIR_HEAT * values["supply_airflow"] * rise)  # type: ignore[operator]
    return {
        z: round(total * values[f"zone_{z}_supply_airflow_setpoint"] / wanted)  # type: ignore[operator]
        for z in ZONES
    }


def total_setpoint(values: Mapping[str, object]) -> int:
    """Return the airflow all zones ask for."""
    return sum(int(values[f"zone_{z}_supply_airflow_setpoint"]) for z in ZONES)  # type: ignore[call-overload]
