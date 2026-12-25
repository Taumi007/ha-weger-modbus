"""Tests without Home Assistant."""

from __future__ import annotations

import json
from pathlib import Path

from custom_components.weger_modbus.catalog import (
    POINTS,
    AirflowWatch,
    Kind,
    Point,
    Table,
    decode,
    decode_text,
    plan_blocks,
)

from .conftest import HOLDING

ROOT = Path(__file__).parent.parent / "custom_components/weger_modbus"


def test_decode() -> None:
    """Negative temperatures, tenths, unknown codes and the running bit."""

    def value(kind: Kind, word: int) -> object:
        return decode(Point("x", Table.INPUT, 0, kind), word)

    assert value(Kind.TEMPERATURE, 65486) == -5.0
    assert value(Kind.PERCENT, 616) == 61.6
    assert value(Kind.AIRFLOW, 40000) == 40000
    assert value(Kind.MODE, 1) == "eco"
    assert value(Kind.MODE, 77) is None
    assert value(Kind.RUNNING, 32776) is True
    assert value(Kind.RUNNING, 32768) is False


def test_text() -> None:
    """The first character is in the low byte."""
    assert decode_text(HOLDING[1239]) == "V0.10.01 Titan+"
    assert decode_text(HOLDING[1249]) == "00-0-000 Z1+2"


def test_blocks_cover_every_point() -> None:
    """Few requests of a legal size."""
    blocks = plan_blocks(POINTS.values())
    assert len(blocks) < 20
    assert all(count <= 100 for _, _, count in blocks)
    for point in POINTS.values():
        assert any(
            table is point.table and start <= point.address < start + count
            for table, start, count in blocks
        )


def _values(flow: int, zone_1: int, zone_2: int) -> dict[str, object]:
    return {
        "supply_airflow": flow,
        "zone_1_supply_airflow_setpoint": zone_1,
        "zone_2_supply_airflow_setpoint": zone_2,
    }


def test_airflow_watch() -> None:
    """Only a deviation that lasts counts."""
    watch = AirflowWatch()
    high = _values(6581, 0, 1600)
    assert not watch.update(high, 0)
    assert not watch.update(high, 119)
    assert watch.update(high, 120)
    assert not watch.update(_values(1700, 0, 1600), 130)
    assert not watch.update(high, 140)
    assert not watch.update(_values(500, 0, 0), 900)  # coasting


def test_translations() -> None:
    """All languages have the same texts."""

    def keys(tree: object, path: str = "") -> set[str]:
        if not isinstance(tree, dict):
            return {path}
        return {k for name, sub in tree.items() for k in keys(sub, f"{path}.{name}")}

    strings = json.loads((ROOT / "strings.json").read_text())
    for language in ("de", "en"):
        texts = json.loads((ROOT / f"translations/{language}.json").read_text())
        assert keys(texts) == keys(strings)
