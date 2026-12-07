"""Tests for SheetMetalRuleStore, bend allowance, and schema validation."""

import math

import pytest

from pymodeler.core.sheet_metal import (
    SheetMetalRuleStore,
    SheetMetalRuleValidationError,
    validate_sheet_metal_rule_data,
    bend_allowance,
    bend_deduction,
    compute_flat_length,
    compute_flat_length_from_outside,
    generate_flat_pattern_polyline,
    generate_flat_pattern_with_arcs,
    generate_bend_table,
    generate_bend_table_for_rule,
    bend_table_to_csv,
    create_default_sheet_metal_rules,
    export_flat_pattern_to_dxf,
    generate_multi_body_flat_patterns,
    export_multi_body_flat_patterns_to_dxf,
    generate_branched_flat_pattern,
    export_branched_flat_pattern_to_dxf,
)


def test_bend_allowance_formula():
    # BA = (π/180) * A * (R + K*T)
    ba = bend_allowance(1.0, 1.0, 90, 0.33)
    expected = (math.pi / 180.0) * 90 * (1.0 + 0.33 * 1.0)
    assert ba == pytest.approx(expected)


def test_default_rules():
    store = create_default_sheet_metal_rules()
    assert len(store.data["rules"]) >= 2
    validate_sheet_metal_rule_data(store.to_dict())


def test_bend_table_csv():
    rows = generate_bend_table(1.5, 1.0, 0.33)
    csv = bend_table_to_csv(rows, "test")
    assert "angle_deg" in csv
    assert "90" in csv


def test_flat_length():
    fl = compute_flat_length([10, 20], [90], 1.0, 1.0, 0.33)
    ba = bend_allowance(1.0, 1.0, 90, 0.33)
    assert fl == pytest.approx(30 + ba)


def test_export_dxf_basic():
    pat = generate_branched_flat_pattern({"length": 5})
    dxf = export_flat_pattern_to_dxf(pat)
    assert "EOF" in dxf
    assert "LWPOLYLINE" in dxf
