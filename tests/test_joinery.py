"""Tests for JoineryRules manufacturing helper."""

from __future__ import annotations

import json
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


def test_import_rules_bulk():
    store = JoineryRules()
    # seed one
    store.add_rule({"name": "Existing", "joint_type": "dowel", "strength_rating": 2})

    incoming = [
        {"name": "New A", "joint_type": "dado", "strength_rating": 3},
        {"name": "New B", "joint_type": "screw", "preferred_materials": ["metal"]},
        {"name": "Existing", "joint_type": "confirmat", "strength_rating": 5},  # duplicate name
        {"name": "New C", "joint_type": "biscuit"},
    ]

    # Default: skip existing names
    summary = store.import_rules(incoming)
    assert summary["added"] == 3
    assert summary["updated"] == 0
    assert summary["skipped"] == 1
    assert len(store.rules) == 4
    assert store.get_rule_by_name("Existing")["strength_rating"] == 2  # unchanged
    assert store.get_rule_by_name("New A") is not None

    # Overwrite mode
    store2 = JoineryRules()
    store2.add_rule({"name": "Keep", "joint_type": "dowel"})
    summary2 = store2.import_rules(
        [
            {"name": "Keep", "joint_type": "dado", "strength_rating": 4},
            {"name": "Extra", "joint_type": "rabbet"},
        ],
        overwrite=True,
    )
    assert summary2["added"] == 1
    assert summary2["updated"] == 1
    assert store2.get_rule_by_name("Keep")["joint_type"] == "dado"
    assert store2.get_rule_by_name("Keep")["strength_rating"] == 4
    assert len(store2.rules) == 2

    # Empty list is a no-op
    assert store.import_rules([]) == {"added": 0, "updated": 0, "skipped": 0, "errors": []}

    # Invalid rule raises by default
    with pytest.raises(Exception):
        store.import_rules([{"joint_type": "dowel"}])  # missing name

    # skip_invalid continues
    summary3 = store.import_rules(
        [
            {"name": "Good", "joint_type": "dowel"},
            {"joint_type": "bad"},  # invalid
        ],
        skip_invalid=True,
    )
    assert summary3["added"] == 1
    assert summary3["skipped"] >= 1
    assert summary3["errors"]
    assert store.get_rule_by_name("Good") is not None


def test_import_rules_from_json_like(tmp_path):
    """Simulate bulk load from an external JSON list of rules."""
    store = create_default_joinery_rules()
    original_count = len(store.rules)
    extra = [
        {
            "name": "Imported Template",
            "joint_type": "dowel",
            "description": "From external library",
            "preferred_materials": ["wood"],
            "min_thickness": 10.0,
            "max_thickness": 20.0,
            "strength_rating": 3,
        }
    ]
    path = tmp_path / "extra.json"
    path.write_text(json.dumps(extra), encoding="utf-8")
    loaded = json.loads(path.read_text(encoding="utf-8"))
    summary = store.import_rules(loaded)
    assert summary["added"] == 1
    assert len(store.rules) == original_count + 1
    assert store.get_rule_by_name("Imported Template") is not None
    store.validate()


def test_export_rules_list_roundtrip():
    """export_rules_list produces a plain list that import_rules can re-ingest."""
    store = create_default_joinery_rules()
    exported = store.export_rules_list()
    assert isinstance(exported, list)
    assert len(exported) == len(store.rules)
    assert all(isinstance(r, dict) and r.get("name") for r in exported)

    # Fresh store can import the list
    fresh = JoineryRules(name="Empty")
    summary = fresh.import_rules(exported, overwrite=False)
    assert summary["added"] == len(exported)
    assert len(fresh.rules) == len(exported)
    # Names match
    exported_names = {r["name"] for r in exported}
    fresh_names = {r["name"] for r in fresh.rules}
    assert exported_names == fresh_names
    fresh.validate()


def test_compute_fastener_positions():
    from pymodeler.core.joinery import compute_fastener_positions

    # Basic case: length 200, spacing 50, edge 20 → 20, 70, 120, 170
    pos = compute_fastener_positions(200.0, spacing=50.0, edge_distance=20.0)
    assert pos == [20.0, 70.0, 120.0, 170.0]

    # Too short for even one
    assert compute_fastener_positions(30.0, spacing=50.0, edge_distance=20.0) == []

    # No spacing
    assert compute_fastener_positions(100.0, spacing=None, edge_distance=10.0) == []
    assert compute_fastener_positions(100.0, spacing=0.0) == []

    # Zero edge distance
    pos2 = compute_fastener_positions(100.0, spacing=40.0, edge_distance=0.0)
    assert pos2 == [0.0, 40.0, 80.0]


def test_suggest_fastener_positions():
    store = create_default_joinery_rules()
    # 18mm Dowel has spacing 64, edge 20
    rule = store.get_rule_by_name("18mm Dowel Joint")
    assert rule is not None
    rid = rule["id"]
    pos = store.suggest_fastener_positions(300.0, rule_id=rid)
    # 20, 84, 148, 212, 276
    assert pos[0] == 20.0
    assert pos[-1] <= 280.0
    assert all(p >= 20.0 and p <= 280.0 for p in pos)
    assert len(pos) >= 4

    # Via raw rule dict
    pos2 = store.suggest_fastener_positions(100.0, rule={"spacing": 30.0, "edge_distance": 10.0})
    assert pos2 == [10.0, 40.0, 70.0]

    # Missing rule
    assert store.suggest_fastener_positions(100.0, rule_id="nope") == []
    assert store.suggest_fastener_positions(100.0) == []


def test_edge_geometry_and_generate_holes():
    from pymodeler.core.mesh import Mesh
    from pymodeler.core.sketch import edge_geometry_from_selection
    from pymodeler.core.joinery import JoineryRules

    verts = [[0.0, 0.0, 0.0], [200.0, 0.0, 0.0], [200.0, 5.0, 0.0], [0.0, 5.0, 0.0]]
    faces = [[0, 1, 2, 3]]
    mesh = Mesh(vertices=verts, faces=faces, name="test_plate")
    geom = edge_geometry_from_selection(mesh, [0])
    assert geom is not None
    assert abs(geom["length"] - 200.0) < 1e-6
    assert geom["start"] == [0.0, 0.0, 0.0]
    assert abs(geom["direction"][0] - 1.0) < 1e-6

    store = JoineryRules()
    store.add_rule({
        "name": "Test Dowel",
        "joint_type": "dowel",
        "fastener_diameter": 8.0,
        "fastener_length": 25.0,
        "spacing": 50.0,
        "edge_distance": 20.0,
    })
    rid = store.rules[0]["id"]
    holes = store.generate_hole_features(
        geom["length"],
        start=geom["start"],
        direction=geom["direction"],
        rule_id=rid,
    )
    assert len(holes) == 4
    assert abs(holes[0].center[0] - 20.0) < 1e-6
    assert holes[0].diameter == 8.0
    assert holes[0].depth == 25.0


def test_multi_edge_chain_hole_placement():
    """Holes are placed along path length of a multi-edge chain, not the chord."""
    from pymodeler.core.mesh import Mesh
    from pymodeler.core.sketch import edge_geometry_from_selection
    from pymodeler.core.joinery import JoineryRules

    # L-shaped plate: two edges forming an L (0->1 along X 100mm, 1->2 along Y 100mm)
    verts = [
        [0.0, 0.0, 0.0],
        [100.0, 0.0, 0.0],
        [100.0, 100.0, 0.0],
        [0.0, 100.0, 0.0],
    ]
    faces = [[0, 1, 2, 3]]
    mesh = Mesh(vertices=verts, faces=faces, name="l_plate")
    # Unique edges: we need the two that form the L. 
    # unique_edges sorted: (0,1), (0,3), (1,2), (2,3) roughly
    # Select the chain 0-1-2. Find indices of edges (0,1) and (1,2)
    from pymodeler.render.viewport import extract_unique_edges
    unique = extract_unique_edges(mesh.faces)
    # unique is list of (min,max) pairs sorted
    idx_01 = next(i for i, e in enumerate(unique) if set(e) == {0, 1})
    idx_12 = next(i for i, e in enumerate(unique) if set(e) == {1, 2})
    geom = edge_geometry_from_selection(mesh, [idx_01, idx_12])
    assert geom is not None
    assert abs(geom["length"] - 200.0) < 1e-4  # path length 100+100
    assert "polyline" in geom
    assert len(geom["polyline"]) == 3

    store = JoineryRules()
    store.add_rule({
        "name": "L Dowel",
        "joint_type": "dowel",
        "fastener_diameter": 6.0,
        "fastener_length": 20.0,
        "spacing": 80.0,
        "edge_distance": 30.0,
    })
    rid = store.rules[0]["id"]
    # Path positions: 30, 110  (30+80)  — 110 is 10 mm into the second segment
    holes = store.generate_hole_features(
        polyline=geom["polyline"],
        rule_id=rid,
    )
    assert len(holes) == 2
    # First hole at 30 mm along X
    assert abs(holes[0].center[0] - 30.0) < 1e-3
    assert abs(holes[0].center[1] - 0.0) < 1e-3
    # Second hole at 110 mm path = 10 mm along Y from (100,0)
    assert abs(holes[1].center[0] - 100.0) < 1e-3
    assert abs(holes[1].center[1] - 10.0) < 1e-3
    assert holes[0].diameter == 6.0


def test_closed_loop_hole_generation():
    """Closed rectangular boundary places holes around the full perimeter."""
    from pymodeler.core.mesh import Mesh
    from pymodeler.core.sketch import edge_geometry_from_selection
    from pymodeler.render.viewport import extract_unique_edges
    from pymodeler.core.joinery import JoineryRules

    # 100 x 50 rectangle → perimeter 300
    verts = [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [100.0, 50.0, 0.0], [0.0, 50.0, 0.0]]
    faces = [[0, 1, 2, 3]]
    mesh = Mesh(vertices=verts, faces=faces, name="rect")
    unique = extract_unique_edges(mesh.faces)
    all_idx = list(range(len(unique)))
    geom = edge_geometry_from_selection(mesh, all_idx)
    assert geom is not None
    assert geom.get("closed") is True
    assert abs(geom["length"] - 300.0) < 1e-4
    assert len(geom["polyline"]) == 4

    store = JoineryRules()
    store.add_rule({
        "name": "Perimeter Dowels",
        "joint_type": "dowel",
        "fastener_diameter": 5.0,
        "fastener_length": 15.0,
        "spacing": 80.0,
        "edge_distance": 15.0,
    })
    rid = store.rules[0]["id"]
    holes = store.generate_hole_features(
        length=geom["length"],
        polyline=geom["polyline"],
        closed=True,
        rule_id=rid,
    )
    # Usable length 300 - 2*15 = 270; spacing 80 → positions 15, 95, 175, 255
    assert len(holes) >= 3
    # First hole should be 15 mm along the first edge (x direction)
    assert abs(holes[0].center[0] - 15.0) < 1e-3
    assert abs(holes[0].center[1] - 0.0) < 1e-3
    assert holes[0].diameter == 5.0


def test_multi_component_edge_geometries():
    """Two disconnected edges produce two independent geometry dicts."""
    from pymodeler.core.mesh import Mesh
    from pymodeler.core.sketch import edge_geometries_from_selection
    from pymodeler.render.viewport import extract_unique_edges

    verts = [
        [0.0, 0.0, 0.0], [100.0, 0.0, 0.0],
        [0.0, 50.0, 0.0], [100.0, 50.0, 0.0],
    ]
    faces = [[0, 1, 3, 2]]
    mesh = Mesh(vertices=verts, faces=faces, name="two_edges")
    unique = extract_unique_edges(mesh.faces)
    long_idxs = []
    for i, (a, b) in enumerate(unique):
        va, vb = verts[a], verts[b]
        length = ((va[0]-vb[0])**2 + (va[1]-vb[1])**2)**0.5
        if abs(length - 100.0) < 1e-3:
            long_idxs.append(i)
    assert len(long_idxs) == 2

    geoms = edge_geometries_from_selection(mesh, long_idxs)
    assert len(geoms) == 2
    for g in geoms:
        assert abs(g["length"] - 100.0) < 1e-3
        assert g.get("closed") is False
        assert len(g["polyline"]) == 2
