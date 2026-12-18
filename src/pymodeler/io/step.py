"""Basic faceted STEP (ISO 10303-21) export stub.

Pure-Python writer for a triangulated Mesh as a minimal STEP file.
Produces a valid header + product structure plus vertex and face entities.
This is a faceted approximation stub (not a full analytic B-Rep).
Many CAD systems can open it as geometry; full solid topology comes later
when a geometry kernel is available.

Research: docs/research/step-export.md
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from pymodeler.core.mesh import Mesh


def _generate_step_lines(mesh: Mesh) -> list[str]:
    """Build the list of STEP lines for the given mesh.

    Units are always millimeters (the project base unit). A note is
    included in the FILE_DESCRIPTION so importers can see the intent.
    Explicit SI_UNIT / LENGTH_UNIT entities and a geometric representation
    context are also emitted so the file is more standards-compliant.
    """
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    name = mesh.name or "PyModelerMesh"

    lines: list[str] = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('PyModeler faceted STEP stub','Units: millimeters'),'2;1');",
        f"FILE_NAME('{name}','{now}',('PyModeler'),('PyModeler'),'PyModeler step stub','PyModeler','');",
        "FILE_SCHEMA(('AUTOMOTIVE_DESIGN'));",
        "ENDSEC;",
        "DATA;",
    ]

    # Minimal product structure (IDs start at 1)
    eid = 1
    lines += [
        f"#{eid}=APPLICATION_CONTEXT('mechanical design');",
    ]
    eid += 1
    app_ctx = eid - 1

    # Explicit millimeter units + geometric context (more standards-compliant)
    lines += [
        f"#{eid}=(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT(.MILLI.,.METRE.));",
    ]
    length_unit = eid
    eid += 1
    lines += [
        f"#{eid}=(ANGLE_UNIT() NAMED_UNIT(*) SI_UNIT($,.RADIAN.));",
    ]
    angle_unit = eid
    eid += 1
    lines += [
        f"#{eid}=(SOLID_ANGLE_UNIT() NAMED_UNIT(*) SI_UNIT($,.STERADIAN.));",
    ]
    solid_angle_unit = eid
    eid += 1
    lines += [
        f"#{eid}=UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-07),#{length_unit},'distance_accuracy_value','confusion accuracy');",
    ]
    uncertainty = eid
    eid += 1
    lines += [
        f"#{eid}=(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{uncertainty})) GLOBAL_UNIT_ASSIGNED_CONTEXT((#{length_unit},#{angle_unit},#{solid_angle_unit})));",
    ]
    geom_ctx = eid
    eid += 1

    lines += [
        f"#{eid}=PRODUCT_CONTEXT('',#{app_ctx},'');",
    ]
    eid += 1
    lines += [
        f"#{eid}=PRODUCT('{name}','{name}','',(#{eid-1}));",
    ]
    eid += 1
    product = eid - 1
    lines += [
        f"#{eid}=PRODUCT_DEFINITION_FORMATION('1',$,#{product});",
    ]
    eid += 1
    lines += [
        f"#{eid}=PRODUCT_DEFINITION('design',$,#{eid-1},#{app_ctx});",
    ]
    eid += 1
    lines += [
        f"#{eid}=PRODUCT_DEFINITION_SHAPE('',#{eid-1});",
    ]
    eid += 1
    shape_def = eid - 1

    # Vertices as CARTESIAN_POINT
    vert_ids: list[int] = []
    for v in mesh.vertices:
        x, y, z = (float(c) for c in v)
        lines.append(f"#{eid}=CARTESIAN_POINT('',({x},{y},{z}));")
        vert_ids.append(eid)
        eid += 1

    # Shared unique edges for proper faceted B-Rep topology.
    # Each undirected edge is emitted once as EDGE_CURVE; faces reference it
    # via ORIENTED_EDGE with the correct orientation.
    unique_edges: dict[tuple[int, int], int] = {}  # (min_v, max_v) -> edge_curve_id
    # Also store the canonical direction (from -> to) used when creating the EDGE_CURVE
    edge_direction: dict[tuple[int, int], tuple[int, int]] = {}

    # First pass: collect all unique undirected edges
    for face in mesh.faces:
        if len(face) < 3:
            continue
        n = len(face)
        for i in range(n):
            a = face[i]
            b = face[(i + 1) % n]
            key = (min(a, b), max(a, b))
            if key not in unique_edges:
                # Create supporting geometry for this unique edge
                p_from = vert_ids[key[0]]
                p_to = vert_ids[key[1]]
                # VECTOR from p_from toward p_to (magnitude 1 for simplicity)
                lines.append(f"#{eid}=VECTOR('',#{p_from},1.);")
                vec = eid
                eid += 1
                lines.append(f"#{eid}=LINE('',#{p_from},#{vec});")
                line = eid
                eid += 1
                # EDGE_CURVE oriented from key[0] -> key[1]
                lines.append(f"#{eid}=EDGE_CURVE('',#{p_from},#{p_to},#{line},.T.);")
                edge_curve = eid
                unique_edges[key] = edge_curve
                edge_direction[key] = (key[0], key[1])
                eid += 1

    # Second pass: build faces using oriented references to shared edges
    face_ids: list[int] = []
    for face in mesh.faces:
        if len(face) < 3:
            continue
        n = len(face)
        oriented_edges: list[int] = []
        for i in range(n):
            a = face[i]
            b = face[(i + 1) % n]
            key = (min(a, b), max(a, b))
            edge_curve = unique_edges[key]
            # Determine if the face direction matches the EDGE_CURVE orientation
            # EDGE_CURVE is always key[0] -> key[1]
            orientation = ".T." if (a, b) == edge_direction[key] else ".F."
            lines.append(f"#{eid}=ORIENTED_EDGE('',*,*,#{edge_curve},{orientation});")
            oriented_edges.append(eid)
            eid += 1
        # EDGE_LOOP from the oriented edges
        edges_list = ",".join(f"#{oe}" for oe in oriented_edges)
        lines.append(f"#{eid}=EDGE_LOOP('',({edges_list}));")
        loop = eid
        eid += 1
        lines.append(f"#{eid}=FACE_OUTER_BOUND('',#{loop},.T.);")
        bound = eid
        eid += 1
        lines.append(f"#{eid}=FACE('',(#{bound}));")
        face_ids.append(eid)
        eid += 1

    # Collect faces into a shell / representation
    if face_ids:
        faces_list = ",".join(f"#{fid}" for fid in face_ids)
        lines.append(f"#{eid}=CLOSED_SHELL('',({faces_list}));")
        shell = eid
        eid += 1
        lines.append(f"#{eid}=MANIFOLD_SOLID_BREP('',#{shell});")
        solid = eid
        eid += 1
        lines.append(
            f"#{eid}=ADVANCED_BREP_SHAPE_REPRESENTATION('',(#{solid}),#{geom_ctx});"
        )
        rep = eid
        eid += 1
        lines.append(f"#{eid}=SHAPE_DEFINITION_REPRESENTATION(#{shape_def},#{rep});")

    lines += [
        "ENDSEC;",
        "END-ISO-10303-21;",
    ]
    return lines


def export_mesh_to_step(mesh: Mesh, path: str | Path) -> None:
    """Export a Mesh as a minimal faceted STEP file (AP214-style stub).

    Writes ISO-10303-21 clear text containing:
    - Standard header (includes units note: millimeters)
    - Explicit SI_UNIT (.MILLI., .METRE.) + geometric representation context
    - Product / shape definition
    - CARTESIAN_POINT for every vertex
    - EDGE_LOOP / shared EDGE_CURVE / LINE topology for each face (improved faceted B-Rep with shared edges)
    - FACE / FACE_OUTER_BOUND / CLOSED_SHELL / MANIFOLD_SOLID_BREP

    The result is a documented stub suitable for round-trip testing and
    later replacement by a real kernel-backed exporter.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = _generate_step_lines(mesh)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_mesh_to_step_str(mesh: Mesh) -> str:
    """Return the STEP content as a string (useful for tests / previews).

    Same content as ``export_mesh_to_step`` would write to disk.
    """
    lines = _generate_step_lines(mesh)
    return "\n".join(lines) + "\n"


def choose_mesh_for_step_export(
    part_body: Mesh | None,
    viewport_mesh: Mesh | None,
    fallback: Mesh | None = None,
) -> tuple[Mesh, str]:
    """Select the mesh to export and a human-readable source label.

    Preference order:
    1. Current Part's recomputed body (if present and has faces)
    2. Viewport's active mesh (if present and has faces)
    3. Explicit fallback (usually a sample cube)

    Returns (mesh, source_label).
    """
    if part_body is not None and getattr(part_body, "faces", None):
        label = getattr(part_body, "name", None) or "part body"
        return part_body, f"part body ({label})"
    if viewport_mesh is not None and getattr(viewport_mesh, "faces", None):
        label = getattr(viewport_mesh, "name", None) or "active mesh"
        return viewport_mesh, f"active mesh ({label})"
    if fallback is not None:
        return fallback, "sample cube"
    # Last-resort empty-ish cube so callers always get a Mesh
    from pymodeler.core.mesh import create_cube

    cube = create_cube(size=50.0, name="SampleCube")
    return cube, "sample cube"
