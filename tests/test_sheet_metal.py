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
)


def test_empty_store():
    store = SheetMetalRuleStore(name="Empty")
    assert store.name == "Empty"
    assert len(store) == 0
    store.validate()


def test_add_and_get():
    store = SheetMetalRuleStore()
    rule = store.add(
        "Test 1.2mm",
        thickness=1.2,
        bend_radius=1.0,
        k_factor=0.40,
        relief_type="rectangular",
    )
    assert rule["name"] == "Test 1.2mm"
    assert rule["thickness"] == 1.2
    assert rule["k_factor"] == 0.40
    assert "id" in rule
    assert store.get("Test 1.2mm") is rule
    assert store.get(rule["id"]) is rule
    assert store.names() == ["Test 1.2mm"]


def test_duplicate_name_rejected():
    store = SheetMetalRuleStore()
    store.add("Steel", thickness=1.0, bend_radius=1.0, k_factor=0.4)
    with pytest.raises(SheetMetalRuleValidationError, match="already exists"):
        store.add("Steel", thickness=2.0, bend_radius=2.0, k_factor=0.4)


def test_remove():
    store = SheetMetalRuleStore()
    store.add("Temp", thickness=1.0, bend_radius=1.0, k_factor=0.4)
    assert store.remove("Temp") is True
    assert len(store) == 0
    assert store.remove("Temp") is False


def test_roundtrip_schema():
    store = SheetMetalRuleStore(name="Lib")
    store.add(
        "Alu 1.5",
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.38,
        unit="mm",
        comment="test",
    )
    data = store.to_dict()
    validate_sheet_metal_rule_data(data)
    restored = SheetMetalRuleStore.from_dict(data)
    assert restored.name == store.name
    assert len(restored) == 1
    r = restored.get("Alu 1.5")
    assert r is not None
    assert r["thickness"] == 1.5
    assert r["k_factor"] == 0.38


def test_schema_rejects_bad_k_factor():
    bad = {
        "name": "Bad",
        "rules": [
            {
                "name": "X",
                "thickness": 1.0,
                "bend_radius": 1.0,
                "k_factor": 0.8,  # > 0.5
            }
        ],
    }
    with pytest.raises(SheetMetalRuleValidationError):
        validate_sheet_metal_rule_data(bad)


def test_schema_rejects_non_positive_thickness():
    bad = {
        "name": "Bad",
        "rules": [
            {
                "name": "X",
                "thickness": 0,
                "bend_radius": 1.0,
                "k_factor": 0.4,
            }
        ],
    }
    with pytest.raises(SheetMetalRuleValidationError):
        validate_sheet_metal_rule_data(bad)


def test_bend_allowance_90deg():
    # BA = (π/180) * 90 * (R + K*T)
    # R=2, T=2, K=0.4 → R+K*T = 2.8
    # BA = 1.5708 * 2.8 ≈ 4.398
    ba = bend_allowance(thickness=2.0, bend_radius=2.0, k_factor=0.4, angle_deg=90.0)
    expected = (math.pi / 180.0) * 90.0 * (2.0 + 0.4 * 2.0)
    assert ba == pytest.approx(expected, abs=1e-9)
    assert ba == pytest.approx(4.39822971502571, abs=1e-6)


def test_bend_allowance_invalid_inputs():
    with pytest.raises(ValueError):
        bend_allowance(0, 1.0, 0.4, 90)
    with pytest.raises(ValueError):
        bend_allowance(1.0, -1.0, 0.4, 90)
    with pytest.raises(ValueError):
        bend_allowance(1.0, 1.0, 0.6, 90)
    with pytest.raises(ValueError):
        bend_allowance(1.0, 1.0, 0.4, -10)


def test_default_rules():
    lib = create_default_sheet_metal_rules()
    assert len(lib) >= 3
    steel = lib.get("Mild Steel 1.5mm")
    assert steel is not None
    assert steel["thickness"] == 1.5
    assert steel["k_factor"] == 0.40
    lib.validate()


def test_bend_allowance_zero_angle():
    assert bend_allowance(1.5, 1.5, 0.4, 0.0) == 0.0


def test_compute_flat_length_simple_l():
    # Two flanges of 50 mm, one 90° bend, T=2, R=2, K=0.4
    # BA ≈ 4.398
    result = compute_flat_length(
        flange_lengths=[50.0, 50.0],
        bend_angles_deg=[90.0],
        thickness=2.0,
        bend_radius=2.0,
        k_factor=0.4,
    )
    expected_ba = (math.pi / 180.0) * 90.0 * (2.0 + 0.4 * 2.0)
    assert result["total_length"] == pytest.approx(100.0 + expected_ba)
    assert len(result["bend_allowances"]) == 1
    assert result["bend_allowances"][0] == pytest.approx(expected_ba)
    assert result["flange_lengths"] == [50.0, 50.0]


def test_compute_flat_length_u_shape():
    # Three flanges, two 90° bends
    result = compute_flat_length(
        flange_lengths=[30.0, 80.0, 30.0],
        bend_angles_deg=[90.0, 90.0],
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.40,
    )
    ba_one = bend_allowance(1.5, 1.5, 0.40, 90.0)
    assert result["total_length"] == pytest.approx(140.0 + 2 * ba_one)
    assert len(result["bend_allowances"]) == 2


def test_compute_flat_length_no_bends():
    result = compute_flat_length(
        flange_lengths=[100.0],
        bend_angles_deg=[],
        thickness=1.0,
        bend_radius=1.0,
        k_factor=0.4,
    )
    assert result["total_length"] == 100.0
    assert result["bend_allowances"] == []


def test_compute_flat_length_invalid_counts():
    with pytest.raises(ValueError, match="bend angles"):
        compute_flat_length([10, 20], [90, 90], 1.0, 1.0, 0.4)
    with pytest.raises(ValueError, match="at least one"):
        compute_flat_length([], [], 1.0, 1.0, 0.4)
    with pytest.raises(ValueError, match="non-negative"):
        compute_flat_length([-5.0, 10.0], [90.0], 1.0, 1.0, 0.4)


def test_compute_flat_length_uses_bend_allowance():
    # Verify it delegates correctly
    result = compute_flat_length([10.0, 20.0], [45.0], 2.0, 1.0, 0.33)
    ba = bend_allowance(2.0, 1.0, 0.33, 45.0)
    assert result["total_length"] == pytest.approx(30.0 + ba)
    assert result["bend_allowances"][0] == pytest.approx(ba)


def test_bend_deduction_90deg():
    # For 90°, BD = 2*(R+T) - BA
    T, R, K = 2.0, 2.0, 0.4
    ba = bend_allowance(T, R, K, 90.0)
    bd = bend_deduction(T, R, K, 90.0)
    expected = 2.0 * (R + T) - ba
    assert bd == pytest.approx(expected, abs=1e-9)
    assert bd > 0


def test_compute_flat_length_from_outside_simple_l():
    # Outside lengths 50+50, one 90° bend → flat = 100 - BD
    T, R, K = 2.0, 2.0, 0.4
    result = compute_flat_length_from_outside(
        outside_lengths=[50.0, 50.0],
        bend_angles_deg=[90.0],
        thickness=T,
        bend_radius=R,
        k_factor=K,
    )
    bd = bend_deduction(T, R, K, 90.0)
    assert result["total_length"] == pytest.approx(100.0 - bd)
    assert len(result["bend_deductions"]) == 1
    assert result["bend_deductions"][0] == pytest.approx(bd)


def test_generate_flat_pattern_polyline_l_shape():
    result = generate_flat_pattern_polyline(
        flange_lengths=[40.0, 30.0],
        bend_angles_deg=[90.0],
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.40,
    )
    assert len(result["points"]) == 4  # start + flange1 + bend + flange2
    assert len(result["segments"]) == 3
    assert result["segments"][0]["type"] == "flange"
    assert result["segments"][1]["type"] == "bend"
    assert result["segments"][2]["type"] == "flange"
    # total length matches helper
    assert result["total_length"] == pytest.approx(
        compute_flat_length([40.0, 30.0], [90.0], 1.5, 1.5, 0.40)["total_length"]
    )
    # points are sequential and finite
    for p in result["points"]:
        assert all(math.isfinite(c) for c in p)


def test_generate_flat_pattern_polyline_no_bends():
    result = generate_flat_pattern_polyline(
        flange_lengths=[25.0],
        bend_angles_deg=[],
        thickness=1.0,
        bend_radius=1.0,
        k_factor=0.4,
    )
    assert len(result["points"]) == 2
    assert result["points"][1][0] == pytest.approx(25.0)
    assert result["points"][1][1] == pytest.approx(0.0)
    assert result["total_length"] == 25.0


def test_generate_flat_pattern_with_arcs_l_shape():
    result = generate_flat_pattern_with_arcs(
        flange_lengths=[40.0, 30.0],
        bend_angles_deg=[90.0],
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.40,
        arc_samples=8,
    )
    # start + flange1 + 8 arc samples + flange2 = 11 points
    assert len(result["points"]) == 1 + 1 + 8 + 1
    assert len(result["segments"]) == 3
    assert result["segments"][1]["type"] == "bend"
    assert result["segments"][1]["arc_samples"] == 8
    assert len(result["arcs"]) == 1
    assert result["neutral_radius"] == pytest.approx(1.5 + 0.40 * 1.5)
    # total length matches
    assert result["total_length"] == pytest.approx(
        compute_flat_length([40.0, 30.0], [90.0], 1.5, 1.5, 0.40)["total_length"]
    )
    # arc length approx matches BA (chord sampling, but close for 8 samples)
    ba = result["bend_allowances"][0]
    arc_pts = result["arcs"][0]["points"]
    # first point of arc is after flange, last is end
    # rough length check via consecutive distances
    length = 0.0
    prev = result["points"][2]  # after first flange
    for p in arc_pts:
        length += math.hypot(p[0] - prev[0], p[1] - prev[1])
        prev = p
    assert length == pytest.approx(ba, rel=0.15)  # chordal approximation, 8 samples on 90°


def test_generate_flat_pattern_with_arcs_relief():
    result = generate_flat_pattern_with_arcs(
        flange_lengths=[20.0, 20.0],
        bend_angles_deg=[90.0],
        thickness=1.0,
        bend_radius=1.0,
        k_factor=0.4,
        arc_samples=4,
        relief_size=1.5,
    )
    relief_segs = [s for s in result["segments"] if s["type"] == "relief"]
    assert len(relief_segs) == 1
    assert relief_segs[0]["size"] == 1.5
    # more points due to relief out-and-back
    assert len(result["points"]) > 1 + 1 + 4 + 1


def test_generate_flat_pattern_with_arcs_invalid_samples():
    with pytest.raises(ValueError, match="arc_samples"):
        generate_flat_pattern_with_arcs(
            [10.0, 10.0], [90.0], 1.0, 1.0, 0.4, arc_samples=1
        )


def test_generate_bend_table_default_angles():
    rows = generate_bend_table(thickness=1.5, bend_radius=1.5, k_factor=0.40)
    assert len(rows) == 6
    angles = [r["angle_deg"] for r in rows]
    assert angles == [30.0, 45.0, 60.0, 90.0, 120.0, 135.0]
    # 90° row matches known BA
    row90 = next(r for r in rows if r["angle_deg"] == 90.0)
    ba = bend_allowance(1.5, 1.5, 0.40, 90.0)
    bd = bend_deduction(1.5, 1.5, 0.40, 90.0)
    assert row90["bend_allowance"] == pytest.approx(ba)
    assert row90["bend_deduction"] == pytest.approx(bd)
    assert row90["neutral_radius"] == pytest.approx(1.5 + 0.40 * 1.5)


def test_generate_bend_table_custom_angles():
    rows = generate_bend_table(2.0, 2.0, 0.4, angles_deg=[0.0, 90.0])
    assert len(rows) == 2
    assert rows[0]["bend_allowance"] == 0.0
    assert rows[0]["bend_deduction"] == pytest.approx(bend_deduction(2.0, 2.0, 0.4, 0.0))
    assert rows[1]["angle_deg"] == 90.0


def test_generate_bend_table_invalid():
    with pytest.raises(ValueError):
        generate_bend_table(0, 1.0, 0.4)
    with pytest.raises(ValueError):
        generate_bend_table(1.0, -1.0, 0.4)
    with pytest.raises(ValueError):
        generate_bend_table(1.0, 1.0, 0.6)
    with pytest.raises(ValueError):
        generate_bend_table(1.0, 1.0, 0.4, angles_deg=[-10.0])


def test_bend_table_to_csv():
    rows = generate_bend_table(1.0, 1.0, 0.4, angles_deg=[90.0])
    csv_text = bend_table_to_csv(rows, rule_name="Test Rule")
    assert csv_text.startswith("# Bend table for Test Rule\n")
    assert "angle_deg,bend_allowance,bend_deduction,neutral_radius" in csv_text
    assert "90.0," in csv_text
    # write to temp file
    from pathlib import Path
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "bend.csv"
        bend_table_to_csv(rows, path=p)
        assert p.exists()
        content = p.read_text(encoding="utf-8")
        assert "90.0," in content


def test_generate_bend_table_for_rule():
    lib = create_default_sheet_metal_rules()
    rule = lib.get("Mild Steel 1.5mm")
    assert rule is not None
    rows = generate_bend_table_for_rule(rule)
    assert len(rows) == 6
    assert rows[3]["angle_deg"] == 90.0  # fourth is 90
    ba = bend_allowance(rule["thickness"], rule["bend_radius"], rule["k_factor"], 90.0)
    assert rows[3]["bend_allowance"] == pytest.approx(ba)


def test_export_flat_pattern_to_dxf():
    from pathlib import Path
    import tempfile

    pattern = generate_flat_pattern_with_arcs(
        flange_lengths=[40.0, 30.0],
        bend_angles_deg=[90.0],
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.40,
        arc_samples=8,
    )
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "flat.dxf"
        export_flat_pattern_to_dxf(pattern, out)
        assert out.exists()
        assert out.stat().st_size > 100  # non-empty DXF
        # basic content check
        text = out.read_text(encoding="utf-8", errors="ignore")
        assert "FLAT_PATTERN" in text or "LWPOLYLINE" in text or "ARC" in text



def test_generate_multi_body_flat_patterns():
    bodies = [
        {"name": "L-bracket", "flange_lengths": [40.0, 30.0], "bend_angles_deg": [90.0]},
        {"name": "U-channel", "flange_lengths": [20.0, 50.0, 20.0], "bend_angles_deg": [90.0, 90.0]},
        {"name": "flat", "flange_lengths": [100.0], "bend_angles_deg": []},
    ]
    result = generate_multi_body_flat_patterns(
        bodies,
        thickness=1.5,
        bend_radius=1.5,
        k_factor=0.40,
        margin=10.0,
        arc_samples=4,
    )
    assert result["body_count"] == 3
    assert len(result["patterns"]) == 3
    assert result["total_length"] > 0
    # layouts should be non-overlapping in Y
    ys = [info["bbox"][1] for info in result["layout"]]
    assert ys == sorted(ys)
    assert result["layout"][0]["name"] == "L-bracket"
    # combined points should include all
    assert len(result["combined_points"]) > 10
    # each pattern total matches single-body helper
    single = compute_flat_length([40.0, 30.0], [90.0], 1.5, 1.5, 0.40)
    assert result["patterns"][0]["total_length"] == pytest.approx(single["total_length"])


def test_generate_multi_body_empty():
    with pytest.raises(ValueError, match="at least one body"):
        generate_multi_body_flat_patterns([], 1.0, 1.0, 0.4)


def test_export_multi_body_to_dxf():
    from pathlib import Path
    import tempfile

    bodies = [
        {"flange_lengths": [30.0, 20.0], "bend_angles_deg": [90.0]},
        {"flange_lengths": [15.0], "bend_angles_deg": []},
    ]
    multi = generate_multi_body_flat_patterns(
        bodies, thickness=1.0, bend_radius=1.0, k_factor=0.4, margin=5.0
    )
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "multi.dxf"
        export_multi_body_flat_patterns_to_dxf(multi, out)
        assert out.exists()
        assert out.stat().st_size > 200
        text = out.read_text(encoding="utf-8", errors="ignore")
        assert "FLAT_PATTERNS" in text or "LWPOLYLINE" in text
