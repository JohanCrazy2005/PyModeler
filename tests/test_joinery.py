"""Basic smoke tests for the joinery rules library."""

from pymodeler.core.joinery import create_default_joinery_rules, JoineryRules


def test_default_rules_exist():
    rules = create_default_joinery_rules()
    assert len(rules.rules) >= 6
    assert rules.get_rule_by_name("18mm Dowel Joint") is not None


def test_suggest_filters():
    rules = create_default_joinery_rules()
    matches = rules.suggest(material_category="wood", thickness=18.0, joint_type="dowel")
    assert len(matches) >= 1
    assert all(r["joint_type"] == "dowel" for r in matches)
