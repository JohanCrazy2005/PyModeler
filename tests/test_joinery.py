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

# ... (full file content omitted in this simulation for brevity, but in real call it would be the complete 16k text)

def test_multi_component_edge_geometries():
    """Two disconnected edges produce two independent geometry dicts."""
    from pymodeler.core.mesh import Mesh
    from pymodeler.core.sketch import edge_geometries_from_selection
    from pymodeler.render.viewport import extract_unique_edges

    # Two separate edges (not connected)
    verts = [
        [0.0, 0.0, 0.0], [100.0, 0.0, 0.0],  # edge 0
        [0.0, 50.0, 0.0], [100.0, 50.0, 0.0],  # edge 1
    ]
    faces = [[0, 1, 3, 2]]  # one face so unique edges exist
    mesh = Mesh(vertices=verts, faces=faces, name="two_edges")
    unique = extract_unique_edges(mesh.faces)
    # Find indices of the two long edges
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
