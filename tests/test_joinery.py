"""Tests for JoineryRules manufacturing helper."""

from __future__ import annotations

import pytest

from pymodeler.core.joinery import (
    JoineryRules,
    JoineryValidationError,
    create_default_joinery_rules,
    validate_joinery_data,
)


def test_default_rules_validate():
    store = create_default_joinery_rules()
    data = store.to_dict()
    validate_joinery_data(data)
    assert len(store.rules) >= 6
    assert store.name == "Default Joinery Rules"
    # every rule has required fields
    for r in store.rules:
        assert r["name"]
        assert r["joint_type"]
        assert r["id"]


def test_add_and_remove_rule():
    store = JoineryRules()
    rule = store.add_rule(
        {
            "name": "Test Screw",
            "joint_type": "screw",
            "preferred_materials": ["metal"],
            "strength_rating": 2,
        }
    )
    assert rule["id"]
    assert store.get_rule(rule["id"]) is not None
    assert store.get_rule_by_name("Test Screw") is not None

    assert store.remove_rule(rule["id"]) is True
    assert store.get_rule(rule["id"]) is None
    assert store.remove_rule("nonexistent") is False


def test_update_rule():
    store = JoineryRules()
    rule = store.add_rule(
        {
            "name": "Original",
            "joint_type": "dowel",
            "strength_rating": 3,
            "min_thickness": 10.0,
        }
    )
    rid = rule["id"]
    updated = store.update_rule(
        rid,
        {
            "name": "Updated Name",
            "strength_rating": 5,
            "fastener_diameter": 8.0,
            "preferred_materials": ["composite"],
        },
    )
    assert updated is not None
    assert updated["name"] == "Updated Name"
    assert updated["strength_rating"] == 5
    assert updated["fastener_diameter"] == 8.0
    assert "composite" in updated["preferred_materials"]
    assert updated["min_thickness"] == 10.0  # preserved
    assert store.get_rule(rid)["name"] == "Updated Name"

    # nonexistent
    assert store.update_rule("nope", {"name": "x"}) is None

    # duplicate name conflict
    store.add_rule({"name": "Other", "joint_type": "dado"})
    with pytest.raises(JoineryValidationError, match="already exists"):
        store.update_rule(rid, {"name": "Other"})


def test_duplicate_rule():
    store = JoineryRules()
    original = store.add_rule(
        {
            "name": "Base Rule",
            "joint_type": "dowel",
            "strength_rating": 4,
            "min_thickness": 15.0,
            "preferred_materials": ["wood", "composite"],
            "fastener_diameter": 8.0,
        }
    )
    rid = original["id"]
    copy1 = store.duplicate_rule(rid)
    assert copy1 is not None
    assert copy1["id"] != rid
    assert copy1["name"] == "Base Rule (copy)"
    assert copy1["joint_type"] == "dowel"
    assert copy1["strength_rating"] == 4
    assert copy1["min_thickness"] == 15.0
    assert copy1["fastener_diameter"] == 8.0
    assert set(copy1["preferred_materials"]) == {"wood", "composite"}
    assert len(store.rules) == 2

    # second duplicate gets numbered name
    copy2 = store.duplicate_rule(rid)
    assert copy2 is not None
    assert copy2["name"] == "Base Rule (copy 2)"
    assert len(store.rules) == 3

    # missing source
    assert store.duplicate_rule("no-such-id") is None


def test_duplicate_name_raises():
    store = JoineryRules()
    store.add_rule({"name": "Dup", "joint_type": "dowel"})
    with pytest.raises(JoineryValidationError, match="already exists"):
        store.add_rule({"name": "Dup", "joint_type": "dado"})


def test_from_dict_roundtrip():
    original = create_default_joinery_rules()
    data = original.to_dict()
    restored = JoineryRules.from_dict(data)
    assert restored.name == original.name
    assert len(restored.rules) == len(original.rules)
    assert restored.to_dict()["rules"][0]["name"] == data["rules"][0]["name"]


def test_suggest_joinery_by_material():
    store = create_default_joinery_rules()

    # 18 mm wood should prefer the 18 mm dowel and confirmat-style rules
    suggestions = store.suggest(material_category="wood", thickness=18.0)
    assert len(suggestions) > 0
    names = [s["name"] for s in suggestions]
    assert any("18mm" in n or "Confirmat" in n or "Cam" in n for n in names)

    # thin panel
    thin = store.suggest(material_category="wood", thickness=12.0)
    assert all(
        (s.get("min_thickness") is None or s["min_thickness"] <= 12.0)
        and (s.get("max_thickness") is None or s["max_thickness"] >= 12.0)
        for s in thin
    )

    # joint_type filter
    dados = store.suggest(joint_type="dado")
    assert all(s["joint_type"] == "dado" for s in dados)
    assert len(dados) >= 1


def test_save_load_roundtrip(tmp_path):
    original = create_default_joinery_rules()
    path = tmp_path / "rules.json"
    original.save_to_file(path)
    restored = JoineryRules.load_from_file(path)
    assert restored.name == original.name
    assert len(restored.rules) == len(original.rules)
    assert restored.to_dict()["rules"][0]["name"] == original.to_dict()["rules"][0]["name"]


def test_load_invalid_raises(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"rules": [{"name": "x"}]}', encoding="utf-8")  # missing joint_type
    with pytest.raises(Exception):
        JoineryRules.load_from_file(path)


def test_suggest_without_material_store():
    store = create_default_joinery_rules()
    # No material dict / store → still returns rules (unfiltered beyond limit)
    result = store.suggest_for_material(limit=5)
    assert len(result) <= 5
    assert len(result) > 0

    # With a plain material dict
    mat = {"category": "composite", "thickness": 18.0, "name": "MDF 18"}
    result2 = store.suggest_for_material(material=mat)
    assert len(result2) > 0
    for s in result2:
        preferred = s.get("preferred_materials") or []
        assert "composite" in preferred or not preferred
