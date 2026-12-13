"""Tests for joinery rules (schema validation, store, suggestion helper)."""

import pytest

from pymodeler.core import (
    Part,
    MaterialStore,
    create_default_library,
    JoineryRuleStore,
    JoineryRuleValidationError,
    create_default_joinery_rules,
    suggest_joinery,
    validate_joinery_rule_data,
)


def test_default_rules_validate():
    store = create_default_joinery_rules()
    assert len(store) >= 4
    data = store.to_dict()
    validate_joinery_rule_data(data)
    assert "Standard Dado 6mm" in store.names()
    dado = store.get("Standard Dado 6mm")
    assert dado["type"] == "dado"
    assert dado["depth"] == 6.0


def test_add_and_remove_rule():
    store = JoineryRuleStore()
    store.add("Custom Rabbet", type="rabbet", depth=9.0, width_or_diameter=12.0)
    assert len(store) == 1
    assert store.get("Custom Rabbet")["depth"] == 9.0
    assert store.remove("Custom Rabbet")
    assert len(store) == 0
    assert not store.remove("missing")


def test_duplicate_name_raises():
    store = JoineryRuleStore()
    store.add("Unique", type="dowel")
    with pytest.raises(JoineryRuleValidationError):
        store.add("Unique", type="screw")


def test_from_dict_roundtrip():
    original = create_default_joinery_rules()
    data = original.to_dict()
    restored = JoineryRuleStore.from_dict(data)
    assert restored.names() == original.names()
    assert len(restored) == len(original)


def test_suggest_joinery_by_material():
    mats = create_default_library()
    # Baltic Birch is wood
    part_a = Part(name="Shelf")
    part_a.material = "Baltic Birch 18mm"
    part_b = Part(name="Side")
    part_b.material = "Baltic Birch 18mm"

    suggestions = suggest_joinery(part_a, part_b, material_store=mats)
    types = {s["type"] for s in suggestions}
    assert "dado" in types
    assert "dowel" in types
    assert "screw" in types

    # Metal part should still get some (or all if no preferred, but our defaults prefer wood)
    metal = Part(name="Bracket")
    metal.material = "Aluminum 6061"
    metal_sugs = suggest_joinery(part_a, metal, material_store=mats)
    # Rules without material_categories or overlapping will match; our defaults have categories
    # so metal-only pair should return fewer or empty if no overlap
    metal_only = suggest_joinery(metal, metal, material_store=mats)
    assert len(metal_only) == 0 or all(
        not s.get("material_categories") or "metal" in s.get("material_categories", [])
        for s in metal_only
    )


def test_suggest_without_material_store():
    part_a = Part(name="A")
    part_b = Part(name="B")
    # No material → categories empty → all rules suggested (friendly default)
    sugs = suggest_joinery(part_a, part_b)
    assert len(sugs) >= 4
    assert any(s["type"] == "dado" for s in sugs)
