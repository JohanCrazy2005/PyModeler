"""Shop-drawing helpers: isometric + orthographic edge projection and mesh section slices.

Isometric view projects unique mesh edges with a classic 30° isometric transform
(x' = (x - z) * cos(30°), y' = y + (x + z) * sin(30°)).

Orthographic views (front=XY, top=XZ, right=YZ) drop the corresponding axis.

Section views use a face-clip plane intersection that collects line segments
where faces cross the cutting plane (mid-plane by default). Segments are then
chained into continuous polylines (closed loops when possible). These remain
mesh approximations; true analytic section geometry requires a B-Rep kernel.

Silhouette edges are detected by comparing adjacent face normals against the
view direction (opposite signs indicate a silhouette). Used for richer outlines
in orthographic shop drawings.

Simple hidden-line classification (HLR) marks edges that belong to at least one
front-facing face as visible; the remaining edges are treated as hidden. This is
a first-order mesh approximation (no full occlusion testing).

DXF export writes multi-view geometry (iso + orthographic + silhouette + section
+ visible/hidden) to layers via ezdxf for practical shop-drawing hand-off.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from pymodeler.core.mesh import Mesh
from pymodeler.core.part import Part


def _iso_project(p: Sequence[float]) -> Tuple[float, float]:
    """Project a 3D point to 2D using a 30-degree isometric transform."""
    x, y, z = float(p[0]), float(p[1]), float(p[2])
    cos30 = math.cos(math.radians(30.0))
    sin30 = math.sin(math.radians(30.0))
    xp = (x - z) * cos30
    yp = y + (x + z) * sin30
    return (xp, yp)


def _ortho_project(p: Sequence[float], view: str = "front") -> Tuple[float, float]:
    """Orthographic projection: front=XY, top=XZ, right=YZ."""
    x, y, z = float(p[0]), float(p[1]), float(p[2])
    if view == "front":
        return (x, y)
    if view == "top":
        return (x, z)
    if view == "right":
        return (y, z)
    # default front
    return (x, y)


def _project_edges(mesh: Mesh, projector) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Return projected unique edges using the given 3D->2D projector."""
    edges = mesh.get_unique_edges()
    lines = []
    for a, b in edges:
        pa = projector(mesh.vertices[a])
        pb = projector(mesh.vertices[b])
        lines.append((pa, pb))
    return lines


def _project_iso_edges(mesh: Mesh) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Return projected unique edges as list of ((x1,y1), (x2,y2))."""
    return _project_edges(mesh, _iso_project)


def _project_ortho_edges(mesh: Mesh, view: str = "front") -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Orthographic projected unique edges."""
    return _project_edges(mesh, lambda p: _ortho_project(p, view))


def _view_direction(view: str) -> np.ndarray:
    """Return the viewing direction for an orthographic view (camera looks along this)."""
    if view == "front":
        return np.array([0.0, 0.0, -1.0])  # looking toward -Z, project XY
    if view == "top":
        return np.array([0.0, -1.0, 0.0])  # looking toward -Y, project XZ
    if view == "right":
        return np.array([-1.0, 0.0, 0.0])  # looking toward -X, project YZ
    return np.array([0.0, 0.0, -1.0])


def get_silhouette_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    """Return unique edges that are silhouettes for the given orthographic view.

    An edge is a silhouette if:
    - its two adjacent faces have normals whose dots with the view direction
      have opposite signs (classic silhouette), or
    - both faces are edge-on to the view (|n · v| ~ 0), i.e. a pure profile edge.
    Edges with fewer or more than two adjacent faces are skipped.
    """
    if not mesh.faces or not mesh.vertices:
        return []
    view_dir = _view_direction(view)
    ef_map = mesh.edge_face_map()
    silhouettes: List[Tuple[int, int]] = []
    eps = 1e-8
    for edge, face_indices in ef_map.items():
        if len(face_indices) != 2:
            continue
        n1 = np.asarray(mesh.compute_face_normal(face_indices[0]), dtype=float)
        n2 = np.asarray(mesh.compute_face_normal(face_indices[1]), dtype=float)
        d1 = float(np.dot(n1, view_dir))
        d2 = float(np.dot(n2, view_dir))
        # Classic silhouette: opposite sides of the view plane
        if d1 * d2 < 0.0:
            silhouettes.append(edge)
        # Pure profile edge: both faces edge-on to the view direction
        elif abs(d1) < eps and abs(d2) < eps:
            silhouettes.append(edge)
    return sorted(silhouettes)


def _project_silhouette_edges(mesh: Mesh, view: str = "front") -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Project only the silhouette edges for the given view."""
    edges = get_silhouette_edges(mesh, view)
    lines = []
    for a, b in edges:
        pa = _ortho_project(mesh.vertices[a], view)
        pb = _ortho_project(mesh.vertices[b], view)
        lines.append((pa, pb))
    return lines


def get_visible_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    """Return edges that belong to at least one front-facing face.

    Front-facing is defined as face_normal · view_dir < 0, where view_dir is the
    camera look direction (see _view_direction). Edges with any number of
    adjacent faces are considered if at least one is front-facing.
    This is a simple first-order visibility classification (no occlusion test).
    """
    if not mesh.faces or not mesh.vertices:
        return []
    view_dir = _view_direction(view)
    ef_map = mesh.edge_face_map()
    visible: List[Tuple[int, int]] = []
    for edge, face_indices in ef_map.items():
        for fi in face_indices:
            n = np.asarray(mesh.compute_face_normal(fi), dtype=float)
            if float(np.dot(n, view_dir)) < 0.0:
                visible.append(edge)
                break
    return sorted(set(visible))


def get_hidden_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    """Return unique edges that are not marked visible for the given view."""
    if not mesh.faces or not mesh.vertices:
        return []
    visible = set(get_visible_edges(mesh, view))
    all_edges = set(mesh.get_unique_edges())
    return sorted(all_edges - visible)


def get_occlusion_aware_visible_edges(
    mesh: Mesh,
    view: str = "front",
    samples_per_edge: int = 3,
    ray_offset: float = 1e-3,
) -> List[Tuple[int, int]]:
    """Return front-facing edges that are not occluded by the mesh itself.

    Starts from the simple front-facing classification, then samples points along
    each candidate edge and casts a ray from a distant camera position toward the
    sample. If the first intersection is essentially the sample itself, the edge
    is considered visible. This is a practical mesh approximation of occlusion-aware
    HLR (not a full analytic hidden-line removal).

    Falls back to the simple classification if trimesh ray casting is unavailable.
    """
    candidates = get_visible_edges(mesh, view)
    if not candidates or not mesh.vertices:
        return candidates

    try:
        import trimesh
    except ImportError:
        return candidates

    verts = np.asarray(mesh.vertices, dtype=float)
    faces = np.asarray(mesh.faces, dtype=int)
    if faces.size == 0:
        return candidates

    try:
        tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    except Exception:
        return candidates

    view_dir = _view_direction(view)
    # Camera far along the opposite of the look direction
    center = verts.mean(axis=0)
    extent = np.linalg.norm(verts.max(axis=0) - verts.min(axis=0)) or 1.0
    cam_dist = extent * 10.0
    cam_pos = center - view_dir * cam_dist

    visible: List[Tuple[int, int]] = []
    for a, b in candidates:
        pa = verts[a]
        pb = verts[b]
        # Sample points along the edge (including ends, slightly inset)
        ts = np.linspace(0.05, 0.95, max(1, samples_per_edge))
        edge_visible = False
        for t in ts:
            sample = pa + t * (pb - pa)
            # Ray from camera through the sample
            direction = sample - cam_pos
            direction = direction / (np.linalg.norm(direction) or 1.0)
            try:
                locations, index_ray, index_tri = tm.ray.intersects_location(
                    ray_origins=[cam_pos],
                    ray_directions=[direction],
                    multiple_hits=False,
                )
            except Exception:
                edge_visible = True
                break
            if len(locations) == 0:
                # No hit — treat as visible (edge may be coplanar or degenerate)
                edge_visible = True
                break
            hit = locations[0]
            # Distance from camera to hit vs to sample
            dist_hit = np.linalg.norm(hit - cam_pos)
            dist_sample = np.linalg.norm(sample - cam_pos)
            if dist_hit >= dist_sample - ray_offset:
                # Hit is at or behind the sample → sample is visible
                edge_visible = True
                break
        if edge_visible:
            visible.append((a, b))

    return sorted(visible)


def get_occlusion_aware_hidden_edges(
    mesh: Mesh,
    view: str = "front",
    **kwargs,
) -> List[Tuple[int, int]]:
    """Return unique edges not classified as occlusion-aware visible."""
    if not mesh.faces or not mesh.vertices:
        return []
    visible = set(get_occlusion_aware_visible_edges(mesh, view, **kwargs))
    all_edges = set(mesh.get_unique_edges())
    return sorted(all_edges - visible)


def _project_edge_list(mesh: Mesh, edges: Sequence[Tuple[int, int]], view: str) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Project a list of vertex-index edges to 2D using the orthographic projector."""
    lines = []
    for a, b in edges:
        pa = _ortho_project(mesh.vertices[a], view)
        pb = _ortho_project(mesh.vertices[b], view)
        lines.append((pa, pb))
    return lines


def _point_plane_side(p: Sequence[float], plane_point: Sequence[float], plane_normal: Sequence[float]) -> float:
    """Signed distance of point to plane (positive = same side as normal)."""
    p = np.asarray(p, dtype=float)
    pp = np.asarray(plane_point, dtype=float)
    n = np.asarray(plane_normal, dtype=float)
    n = n / (np.linalg.norm(n) or 1.0)
    return float(np.dot(p - pp, n))


def slice_mesh_with_plane(
    mesh: Mesh,
    plane_point: Optional[Sequence[float]] = None,
    plane_normal: Optional[Sequence[float]] = None,
) -> List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]]:
    """Compute face-clip intersection segments of the mesh with a plane.

    Default plane is the mid-plane of the mesh AABB, normal along the longest axis
    (or Z if roughly cubic). Returns 3D line segments.
    """
    if not mesh.faces or not mesh.vertices:
        return []

    verts = np.asarray(mesh.vertices, dtype=float)
    aabb_min = verts.min(axis=0)
    aabb_max = verts.max(axis=0)
    center = (aabb_min + aabb_max) * 0.5
    extents = aabb_max - aabb_min

    if plane_point is None:
        plane_point = center
    if plane_normal is None:
        # Prefer cutting across the longest dimension
        axis = int(np.argmax(extents))
        plane_normal = [0.0, 0.0, 0.0]
        plane_normal[axis] = 1.0

    plane_point = np.asarray(plane_point, dtype=float)
    plane_normal = np.asarray(plane_normal, dtype=float)
    plane_normal = plane_normal / (np.linalg.norm(plane_normal) or 1.0)

    segments: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]] = []

    for face in mesh.faces:
        if len(face) < 3:
            continue
        # Collect intersection points on edges of the face
        pts: List[np.ndarray] = []
        n = len(face)
        for i in range(n):
            ia = face[i]
            ib = face[(i + 1) % n]
            pa = verts[ia]
            pb = verts[ib]
            da = _point_plane_side(pa, plane_point, plane_normal)
            db = _point_plane_side(pb, plane_point, plane_normal)
            # Edge crosses or touches the plane
            if da * db < 0.0 or abs(da) < 1e-8 or abs(db) < 1e-8:
                if abs(da - db) < 1e-12:
                    # Coplanar edge — skip (handled by endpoints if needed)
                    continue
                t = da / (da - db)
                t = max(0.0, min(1.0, t))
                inter = pa + t * (pb - pa)
                pts.append(inter)
        # Deduplicate near-identical points
        unique_pts: List[np.ndarray] = []
        for p in pts:
            if not any(np.linalg.norm(p - u) < 1e-6 for u in unique_pts):
                unique_pts.append(p)
        if len(unique_pts) >= 2:
            # For a triangle/quad we typically get two points
            a = unique_pts[0]
            b = unique_pts[1]
            segments.append((tuple(a.tolist()), tuple(b.tolist())))

    return segments


def project_section_segments(
    segments: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]],
    view: str = "front",
) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Project 3D section segments to 2D for a given view."""
    proj = lambda p: _ortho_project(p, view) if view != "iso" else _iso_project(p)
    return [(proj(a), proj(b)) for a, b in segments]


def chain_section_segments(
    segments: List[Tuple[Tuple[float, float, float], Tuple[float, float, float]]],
    tol: float = 1e-5,
) -> List[List[Tuple[float, float, float]]]:
    """Chain raw face-clip intersection segments into continuous polylines.

    Endpoints that lie within ``tol`` of each other are considered connected.
    Returns a list of polylines (each a list of 3D points). Closed loops are
    detected when the first and last points of a chain coincide; the loop is
    returned without a duplicated closing point.
    This improves projected section geometry for shop drawings without a full
    B-Rep kernel (still a mesh approximation).
    """
    if not segments:
        return []

    # Work with lists so we can mutate
    remaining: List[List[Tuple[float, float, float]]] = [
        [tuple(float(c) for c in a), tuple(float(c) for c in b)] for a, b in segments
    ]

    def _dist(p: Tuple[float, float, float], q: Tuple[float, float, float]) -> float:
        return math.sqrt(sum((float(p[i]) - float(q[i])) ** 2 for i in range(3)))

    polylines: List[List[Tuple[float, float, float]]] = []

    while remaining:
        # Start a new chain from the first remaining segment
        chain = remaining.pop(0)
        extended = True
        while extended:
            extended = False
            head = chain[0]
            tail = chain[-1]
            for i, seg in enumerate(remaining):
                a, b = seg[0], seg[1]
                # Match either end of the candidate segment to head or tail
                if _dist(tail, a) < tol:
                    chain.append(b)
                    remaining.pop(i)
                    extended = True
                    break
                if _dist(tail, b) < tol:
                    chain.append(a)
                    remaining.pop(i)
                    extended = True
                    break
                if _dist(head, a) < tol:
                    chain.insert(0, b)
                    remaining.pop(i)
                    extended = True
                    break
                if _dist(head, b) < tol:
                    chain.insert(0, a)
                    remaining.pop(i)
                    extended = True
                    break
        # Close the loop if endpoints meet
        if len(chain) >= 3 and _dist(chain[0], chain[-1]) < tol:
            chain = chain[:-1]  # drop the duplicate closing point
        polylines.append(chain)

    return polylines


def project_section_polylines(
    polylines: List[List[Tuple[float, float, float]]],
    view: str = "front",
) -> List[List[Tuple[float, float]]]:
    """Project chained 3D section polylines to 2D."""
    proj = lambda p: _ortho_project(p, view) if view != "iso" else _iso_project(p)
    return [[proj(p) for p in poly] for poly in polylines]


def shop_drawing_summary(part: Part) -> Dict[str, Any]:
    """Return a lightweight summary of shop-drawing views for a part."""
    body = part.body
    summary: Dict[str, Any] = {
        "part_id": part.id,
        "part_name": part.name,
        "has_body": body is not None,
        "iso_edge_count": 0,
        "ortho_edge_counts": {"front": 0, "top": 0, "right": 0},
        "silhouette_edge_counts": {"front": 0, "top": 0, "right": 0},
        "visible_edge_counts": {"front": 0, "top": 0, "right": 0},
        "hidden_edge_counts": {"front": 0, "top": 0, "right": 0},
        "occlusion_visible_edge_counts": {"front": 0, "top": 0, "right": 0},
        "occlusion_hidden_edge_counts": {"front": 0, "top": 0, "right": 0},
        "section_segment_count": 0,
        "section_polyline_count": 0,
        "notes": "Mesh-based isometric + orthographic projections, silhouette outlines, simple HLR (visible/hidden by front-facing faces) plus optional occlusion-aware refinement via ray casting, and mid-plane face-clip section with chained polylines. Analytic geometry requires a B-Rep kernel. DXF multi-view export available.",
    }
    if body is not None:
        summary["iso_edge_count"] = len(_project_iso_edges(body))
        summary["ortho_edge_counts"] = {
            "front": len(_project_ortho_edges(body, "front")),
            "top": len(_project_ortho_edges(body, "top")),
            "right": len(_project_ortho_edges(body, "right")),
        }
        summary["silhouette_edge_counts"] = {
            "front": len(get_silhouette_edges(body, "front")),
            "top": len(get_silhouette_edges(body, "top")),
            "right": len(get_silhouette_edges(body, "right")),
        }
        summary["visible_edge_counts"] = {
            "front": len(get_visible_edges(body, "front")),
            "top": len(get_visible_edges(body, "top")),
            "right": len(get_visible_edges(body, "right")),
        }
        summary["hidden_edge_counts"] = {
            "front": len(get_hidden_edges(body, "front")),
            "top": len(get_hidden_edges(body, "top")),
            "right": len(get_hidden_edges(body, "right")),
        }
        summary["occlusion_visible_edge_counts"] = {
            "front": len(get_occlusion_aware_visible_edges(body, "front")),
            "top": len(get_occlusion_aware_visible_edges(body, "top")),
            "right": len(get_occlusion_aware_visible_edges(body, "right")),
        }
        summary["occlusion_hidden_edge_counts"] = {
            "front": len(get_occlusion_aware_hidden_edges(body, "front")),
            "top": len(get_occlusion_aware_hidden_edges(body, "top")),
            "right": len(get_occlusion_aware_hidden_edges(body, "right")),
        }
        segs = slice_mesh_with_plane(body)
        summary["section_segment_count"] = len(segs)
        summary["section_polyline_count"] = len(chain_section_segments(segs))
    return summary


def export_part_shop_drawing(part: Part, path: Optional[str] = None) -> Dict[str, Any]:
    """Generate full shop-drawing data for a part (JSON-serializable).

    If path is given, writes the data as JSON. Always returns the data dict.
    """
    import json
    from pathlib import Path

    body = part.body
    data: Dict[str, Any] = {
        "part_id": part.id,
        "part_name": part.name,
        "isometric_edges": [],
        "orthographic": {"front": [], "top": [], "right": []},
        "silhouettes": {"front": [], "top": [], "right": []},
        "visible": {"front": [], "top": [], "right": []},
        "hidden": {"front": [], "top": [], "right": []},
        "occlusion_visible": {"front": [], "top": [], "right": []},
        "occlusion_hidden": {"front": [], "top": [], "right": []},
        "section_segments": [],
        "section_polylines": [],
        "section_projected": {},
        "section_polylines_projected": {},
        "summary": shop_drawing_summary(part),
    }
    if body is not None:
        iso_lines = _project_iso_edges(body)
        data["isometric_edges"] = [
            {"p1": list(p1), "p2": list(p2)} for p1, p2 in iso_lines
        ]
        for view in ("front", "top", "right"):
            lines = _project_ortho_edges(body, view)
            data["orthographic"][view] = [
                {"p1": list(p1), "p2": list(p2)} for p1, p2 in lines
            ]
            sil_lines = _project_silhouette_edges(body, view)
            data["silhouettes"][view] = [
                {"p1": list(p1), "p2": list(p2)} for p1, p2 in sil_lines
            ]
            vis_lines = _project_edge_list(body, get_visible_edges(body, view), view)
            data["visible"][view] = [
                {"p1": list(p1), "p2": list(p2)} for p1, p2 in vis_lines
            ]
            hid_lines = _project_edge_list(body, get_hidden_edges(body, view), view)
            data["hidden"][view] = [
                {"p1": list(p1), "p2": list(p2)} for p1, p2 in hid_lines
            ]
            occ_vis = _project_edge_list(body, get_occlusion_aware_visible_edges(body, view), view)
            data["occlusion_visible"][view] = [
                {"p1": list(p1), "p2": list(p2)} for p1, p2 in occ_vis
            ]
            occ_hid = _project_edge_list(body, get_occlusion_aware_hidden_edges(body, view), view)
            data["occlusion_hidden"][view] = [
                {"p1": list(p1), "p2": list(p2)} for p1, p2 in occ_hid
            ]
        segs = slice_mesh_with_plane(body)
        data["section_segments"] = [
            {"p1": list(a), "p2": list(b)} for a, b in segs
        ]
        polys = chain_section_segments(segs)
        data["section_polylines"] = [
            [list(p) for p in poly] for poly in polys
        ]
        for view in ("front", "top", "right", "iso"):
            proj = project_section_segments(segs, view)
            data["section_projected"][view] = [
                {"p1": list(p1), "p2": list(p2)} for p1, p2 in proj
            ]
            proj_poly = project_section_polylines(polys, view)
            data["section_polylines_projected"][view] = [
                [list(p) for p in poly] for poly in proj_poly
            ]

    if path:
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def export_part_shop_drawing_dxf(part: Part, path: str) -> str:
    """Export multi-view shop drawing (iso + orthographic edges + silhouettes + section) to DXF.

    Layers: ISO, FRONT, TOP, RIGHT, SILHOUETTE_*, VISIBLE_*, HIDDEN_*, OCCLUSION_*, SECTION_*.
    Uses ezdxf. Returns the written path.
    """
    import ezdxf
    from pathlib import Path

    body = part.body
    doc = ezdxf.new(dxfversion="R2010")
    msp = doc.modelspace()

    # Layers
    layers = (
        "ISO", "FRONT", "TOP", "RIGHT",
        "SILHOUETTE_FRONT", "SILHOUETTE_TOP", "SILHOUETTE_RIGHT",
        "VISIBLE_FRONT", "VISIBLE_TOP", "VISIBLE_RIGHT",
        "HIDDEN_FRONT", "HIDDEN_TOP", "HIDDEN_RIGHT",
        "OCCLUSION_VISIBLE_FRONT", "OCCLUSION_VISIBLE_TOP", "OCCLUSION_VISIBLE_RIGHT",
        "OCCLUSION_HIDDEN_FRONT", "OCCLUSION_HIDDEN_TOP", "OCCLUSION_HIDDEN_RIGHT",
        "SECTION_FRONT", "SECTION_TOP", "SECTION_RIGHT",
    )
    for layer in layers:
        if layer not in doc.layers:
            doc.layers.add(layer)

    if body is None:
        doc.saveas(path)
        return path

    # Isometric edges
    for p1, p2 in _project_iso_edges(body):
        msp.add_line(p1, p2, dxfattribs={"layer": "ISO"})

    # Orthographic
    for view, layer in (("front", "FRONT"), ("top", "TOP"), ("right", "RIGHT")):
        for p1, p2 in _project_ortho_edges(body, view):
            msp.add_line(p1, p2, dxfattribs={"layer": layer})

    # Silhouettes (outlines)
    for view, layer in (
        ("front", "SILHOUETTE_FRONT"),
        ("top", "SILHOUETTE_TOP"),
        ("right", "SILHOUETTE_RIGHT"),
    ):
        for p1, p2 in _project_silhouette_edges(body, view):
            msp.add_line(p1, p2, dxfattribs={"layer": layer})

    # Visible edges (front-facing face edges)
    for view, layer in (
        ("front", "VISIBLE_FRONT"),
        ("top", "VISIBLE_TOP"),
        ("right", "VISIBLE_RIGHT"),
    ):
        for p1, p2 in _project_edge_list(body, get_visible_edges(body, view), view):
            msp.add_line(p1, p2, dxfattribs={"layer": layer})

    # Hidden edges
    for view, layer in (
        ("front", "HIDDEN_FRONT"),
        ("top", "HIDDEN_TOP"),
        ("right", "HIDDEN_RIGHT"),
    ):
        for p1, p2 in _project_edge_list(body, get_hidden_edges(body, view), view):
            msp.add_line(p1, p2, dxfattribs={"layer": layer})

    # Occlusion-aware visible / hidden
    for view, layer in (
        ("front", "OCCLUSION_VISIBLE_FRONT"),
        ("top", "OCCLUSION_VISIBLE_TOP"),
        ("right", "OCCLUSION_VISIBLE_RIGHT"),
    ):
        for p1, p2 in _project_edge_list(body, get_occlusion_aware_visible_edges(body, view), view):
            msp.add_line(p1, p2, dxfattribs={"layer": layer})
    for view, layer in (
        ("front", "OCCLUSION_HIDDEN_FRONT"),
        ("top", "OCCLUSION_HIDDEN_TOP"),
        ("right", "OCCLUSION_HIDDEN_RIGHT"),
    ):
        for p1, p2 in _project_edge_list(body, get_occlusion_aware_hidden_edges(body, view), view):
            msp.add_line(p1, p2, dxfattribs={"layer": layer})

    # Section projections (chained polylines preferred for cleaner geometry)
    segs = slice_mesh_with_plane(body)
    polys = chain_section_segments(segs)
    for view, layer in (
        ("front", "SECTION_FRONT"),
        ("top", "SECTION_TOP"),
        ("right", "SECTION_RIGHT"),
    ):
        proj_polys = project_section_polylines(polys, view)
        for poly in proj_polys:
            if len(poly) >= 2:
                # Use LWPOLYLINE for continuous section profiles
                msp.add_lwpolyline(poly, dxfattribs={"layer": layer})
            # Fallback segments if chaining produced nothing usable
        if not proj_polys:
            for p1, p2 in project_section_segments(segs, view):
                msp.add_line(p1, p2, dxfattribs={"layer": layer})

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)
    return path


def _collect_transformed_meshes(assembly) -> List[Mesh]:
    """Return a list of Mesh copies whose vertices have been transformed by each visible instance.

    Instances without a body or marked invisible are skipped. Each returned Mesh is a
    shallow copy of the part body with vertices transformed by the instance transform.
    """
    from pymodeler.core.assembly import Assembly  # local to avoid circular imports at module level

    if not isinstance(assembly, Assembly):
        return []

    meshes: List[Mesh] = []
    for inst in assembly.instances:
        if not inst.visible or inst.part is None or inst.part.body is None:
            continue
        body = inst.part.body
        # Apply instance transform to vertices
        mat = inst.transform.matrix().astype(float)
        verts = np.asarray(body.vertices, dtype=float)
        # Homogeneous
        ones = np.ones((len(verts), 1))
        hom = np.hstack([verts, ones])
        transformed = (mat @ hom.T).T[:, :3]
        new_mesh = Mesh(
            vertices=transformed.tolist(),
            faces=body.faces,
            name=f"{inst.name}_world",
            edges=body.edges,
            normals=None,  # recompute later if needed
            metadata={"instance_id": inst.id, "part_id": inst.part_id},
        )
        meshes.append(new_mesh)
    return meshes


def _merge_meshes(meshes: List[Mesh]) -> Optional[Mesh]:
    """Merge a list of Meshes into a single Mesh (for combined HLR / occlusion)."""
    if not meshes:
        return None
    all_verts: List[List[float]] = []
    all_faces: List[List[int]] = []
    offset = 0
    for m in meshes:
        all_verts.extend(m.vertices)
        for f in m.faces:
            all_faces.append([i + offset for i in f])
        offset += len(m.vertices)
    if not all_verts:
        return None
    return Mesh(vertices=all_verts, faces=all_faces, name="AssemblyMerged")


def _compute_instance_world_centroids(meshes: List[Mesh]) -> List[np.ndarray]:
    """Compute the centroid of each mesh's vertices in world space."""
    cents = []
    for m in meshes:
        if m.vertices:
            cents.append(np.mean(np.asarray(m.vertices, dtype=float), axis=0))
        else:
            cents.append(np.zeros(3, dtype=float))
    return cents


def _explode_meshes(meshes: List[Mesh], explode_factor: float = 0.0) -> List[Mesh]:
    """Return meshes with vertices offset away from the assembly centroid.

    Each instance is moved by explode_factor * (instance_centroid - assembly_centroid).
    Useful for exploded-view shop drawings. factor=0 returns the original list.
    """
    if explode_factor <= 0.0 or len(meshes) < 2:
        return meshes
    cents = _compute_instance_world_centroids(meshes)
    assembly_cent = np.mean(np.stack(cents), axis=0)
    exploded: List[Mesh] = []
    for m, c in zip(meshes, cents):
        direction = c - assembly_cent
        norm = np.linalg.norm(direction)
        if norm < 1e-8:
            direction = np.array([0.0, 0.0, 1.0])
            norm = 1.0
        offset = explode_factor * direction
        verts = np.asarray(m.vertices, dtype=float) + offset
        new_m = Mesh(
            vertices=verts.tolist(),
            faces=m.faces,
            name=(m.name or "mesh") + "_exploded",
            edges=m.edges,
            normals=None,
            metadata={**(m.metadata or {}), "exploded": True, "offset": offset.tolist()},
        )
        exploded.append(new_m)
    return exploded


def shop_drawing_summary_assembly(assembly, explode_factor: float = 0.0) -> Dict[str, Any]:
    """Return a lightweight summary of shop-drawing views for an Assembly.

    Projects edges of every visible instance after applying its transform.
    Optional explode_factor produces an exploded view by offsetting instances
    away from the assembly centroid. Occlusion-aware HLR is computed on the
    (possibly exploded) merged world-space mesh.
    """
    from pymodeler.core.assembly import Assembly

    if not isinstance(assembly, Assembly):
        raise TypeError("Expected an Assembly")

    meshes = _collect_transformed_meshes(assembly)
    if explode_factor > 0.0:
        meshes = _explode_meshes(meshes, explode_factor)
    merged = _merge_meshes(meshes)

    summary: Dict[str, Any] = {
        "assembly_id": assembly.id,
        "assembly_name": assembly.name,
        "instance_count": len(assembly.instances),
        "visible_instance_count": len(meshes),
        "has_body": merged is not None,
        "explode_factor": float(explode_factor),
        "iso_edge_count": 0,
        "ortho_edge_counts": {"front": 0, "top": 0, "right": 0},
        "silhouette_edge_counts": {"front": 0, "top": 0, "right": 0},
        "visible_edge_counts": {"front": 0, "top": 0, "right": 0},
        "hidden_edge_counts": {"front": 0, "top": 0, "right": 0},
        "occlusion_visible_edge_counts": {"front": 0, "top": 0, "right": 0},
        "occlusion_hidden_edge_counts": {"front": 0, "top": 0, "right": 0},
        "notes": "Assembly views: world-space transformed instance meshes, optional exploded offsets, merged for HLR/occlusion. Mesh approximation; analytic sections still require a kernel.",
    }

    if merged is not None:
        summary["iso_edge_count"] = len(_project_iso_edges(merged))
        summary["ortho_edge_counts"] = {
            "front": len(_project_ortho_edges(merged, "front")),
            "top": len(_project_ortho_edges(merged, "top")),
            "right": len(_project_ortho_edges(merged, "right")),
        }
        summary["silhouette_edge_counts"] = {
            "front": len(get_silhouette_edges(merged, "front")),
            "top": len(get_silhouette_edges(merged, "top")),
            "right": len(get_silhouette_edges(merged, "right")),
        }
        summary["visible_edge_counts"] = {
            "front": len(get_visible_edges(merged, "front")),
            "top": len(get_visible_edges(merged, "top")),
            "right": len(get_visible_edges(merged, "right")),
        }
        summary["hidden_edge_counts"] = {
            "front": len(get_hidden_edges(merged, "front")),
            "top": len(get_hidden_edges(merged, "top")),
            "right": len(get_hidden_edges(merged, "right")),
        }
        summary["occlusion_visible_edge_counts"] = {
            "front": len(get_occlusion_aware_visible_edges(merged, "front")),
            "top": len(get_occlusion_aware_visible_edges(merged, "top")),
            "right": len(get_occlusion_aware_visible_edges(merged, "right")),
        }
        summary["occlusion_hidden_edge_counts"] = {
            "front": len(get_occlusion_aware_hidden_edges(merged, "front")),
            "top": len(get_occlusion_aware_hidden_edges(merged, "top")),
            "right": len(get_occlusion_aware_hidden_edges(merged, "right")),
        }
    return summary


def export_assembly_shop_drawing(assembly, path: Optional[str] = None, explode_factor: float = 0.0) -> Dict[str, Any]:
    """Generate shop-drawing data for an Assembly (transformed instance edges + merged HLR).

    Optional explode_factor produces exploded-view projections.
    If path is given, writes a JSON summary. Always returns the data dict.
    """
    import json
    from pathlib import Path

    from pymodeler.core.assembly import Assembly

    if not isinstance(assembly, Assembly):
        raise TypeError("Expected an Assembly")

    meshes = _collect_transformed_meshes(assembly)
    if explode_factor > 0.0:
        meshes = _explode_meshes(meshes, explode_factor)
    merged = _merge_meshes(meshes)

    data: Dict[str, Any] = {
        "assembly_id": assembly.id,
        "assembly_name": assembly.name,
        "explode_factor": float(explode_factor),
        "isometric_edges": [],
        "orthographic": {"front": [], "top": [], "right": []},
        "silhouettes": {"front": [], "top": [], "right": []},
        "visible": {"front": [], "top": [], "right": []},
        "hidden": {"front": [], "top": [], "right": []},
        "occlusion_visible": {"front": [], "top": [], "right": []},
        "occlusion_hidden": {"front": [], "top": [], "right": []},
        "summary": shop_drawing_summary_assembly(assembly, explode_factor),
    }

    if merged is not None:
        iso_lines = _project_iso_edges(merged)
        data["isometric_edges"] = [{"p1": list(p1), "p2": list(p2)} for p1, p2 in iso_lines]
        for view in ("front", "top", "right"):
            lines = _project_ortho_edges(merged, view)
            data["orthographic"][view] = [{"p1": list(p1), "p2": list(p2)} for p1, p2 in lines]
            sil_lines = _project_silhouette_edges(merged, view)
            data["silhouettes"][view] = [{"p1": list(p1), "p2": list(p2)} for p1, p2 in sil_lines]
            vis = _project_edge_list(merged, get_visible_edges(merged, view), view)
            data["visible"][view] = [{"p1": list(p1), "p2": list(p2)} for p1, p2 in vis]
            hid = _project_edge_list(merged, get_hidden_edges(merged, view), view)
            data["hidden"][view] = [{"p1": list(p1), "p2": list(p2)} for p1, p2 in hid]
            occ_vis = _project_edge_list(merged, get_occlusion_aware_visible_edges(merged, view), view)
            data["occlusion_visible"][view] = [{"p1": list(p1), "p2": list(p2)} for p1, p2 in occ_vis]
            occ_hid = _project_edge_list(merged, get_occlusion_aware_hidden_edges(merged, view), view)
            data["occlusion_hidden"][view] = [{"p1": list(p1), "p2": list(p2)} for p1, p2 in occ_hid]

    if path is not None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    return data


def export_assembly_shop_drawing_dxf(
    assembly,
    path: str,
    explode_factor: float = 0.0,
    include_per_instance: bool = False,
) -> str:
    """Export multi-view shop drawing for an Assembly to DXF.

    Shared layers (merged mesh): ISO, FRONT/TOP/RIGHT, SILHOUETTE_*, VISIBLE_*,
    HIDDEN_*, OCCLUSION_* , SECTION_*.

    When include_per_instance is True, each visible instance also gets its own
    orthographic edge layers (INST_<name>_FRONT etc.) plus a section layer
    (INST_<name>_SECTION). Explode factor is respected for both merged and
    per-instance geometry.

    Uses ezdxf. Returns the written path.
    """
    import ezdxf
    from pathlib import Path

    from pymodeler.core.assembly import Assembly

    if not isinstance(assembly, Assembly):
        raise TypeError("Expected an Assembly")

    meshes = _collect_transformed_meshes(assembly)
    if explode_factor > 0.0:
        meshes = _explode_meshes(meshes, explode_factor)
    merged = _merge_meshes(meshes)

    doc = ezdxf.new(dxfversion="R2010")
    msp = doc.modelspace()

    # Shared layers (always present for merged geometry)
    shared_layers = (
        "ISO", "FRONT", "TOP", "RIGHT",
        "SILHOUETTE_FRONT", "SILHOUETTE_TOP", "SILHOUETTE_RIGHT",
        "VISIBLE_FRONT", "VISIBLE_TOP", "VISIBLE_RIGHT",
        "HIDDEN_FRONT", "HIDDEN_TOP", "HIDDEN_RIGHT",
        "OCCLUSION_VISIBLE_FRONT", "OCCLUSION_VISIBLE_TOP", "OCCLUSION_VISIBLE_RIGHT",
        "OCCLUSION_HIDDEN_FRONT", "OCCLUSION_HIDDEN_TOP", "OCCLUSION_HIDDEN_RIGHT",
        "SECTION_FRONT", "SECTION_TOP", "SECTION_RIGHT",
    )
    for layer in shared_layers:
        if layer not in doc.layers:
            doc.layers.add(layer)

    if merged is not None:
        # Isometric
        for p1, p2 in _project_iso_edges(merged):
            msp.add_line(p1, p2, dxfattribs={"layer": "ISO"})

        # Orthographic + silhouettes + simple HLR + occlusion HLR
        for view, layer in (("front", "FRONT"), ("top", "TOP"), ("right", "RIGHT")):
            for p1, p2 in _project_ortho_edges(merged, view):
                msp.add_line(p1, p2, dxfattribs={"layer": layer})

        for view, layer in (
            ("front", "SILHOUETTE_FRONT"),
            ("top", "SILHOUETTE_TOP"),
            ("right", "SILHOUETTE_RIGHT"),
        ):
            for p1, p2 in _project_silhouette_edges(merged, view):
                msp.add_line(p1, p2, dxfattribs={"layer": layer})

        for view, layer in (
            ("front", "VISIBLE_FRONT"),
            ("top", "VISIBLE_TOP"),
            ("right", "VISIBLE_RIGHT"),
        ):
            for p1, p2 in _project_edge_list(merged, get_visible_edges(merged, view), view):
                msp.add_line(p1, p2, dxfattribs={"layer": layer})

        for view, layer in (
            ("front", "HIDDEN_FRONT"),
            ("top", "HIDDEN_TOP"),
            ("right", "HIDDEN_RIGHT"),
        ):
            for p1, p2 in _project_edge_list(merged, get_hidden_edges(merged, view), view):
                msp.add_line(p1, p2, dxfattribs={"layer": layer})

        for view, layer in (
            ("front", "OCCLUSION_VISIBLE_FRONT"),
            ("top", "OCCLUSION_VISIBLE_TOP"),
            ("right", "OCCLUSION_VISIBLE_RIGHT"),
        ):
            for p1, p2 in _project_edge_list(
                merged, get_occlusion_aware_visible_edges(merged, view), view
            ):
                msp.add_line(p1, p2, dxfattribs={"layer": layer})

        for view, layer in (
            ("front", "OCCLUSION_HIDDEN_FRONT"),
            ("top", "OCCLUSION_HIDDEN_TOP"),
            ("right", "OCCLUSION_HIDDEN_RIGHT"),
        ):
            for p1, p2 in _project_edge_list(
                merged, get_occlusion_aware_hidden_edges(merged, view), view
            ):
                msp.add_line(p1, p2, dxfattribs={"layer": layer})

        # Merged section
        segs = slice_mesh_with_plane(merged)
        polys = chain_section_segments(segs)
        for view, layer in (
            ("front", "SECTION_FRONT"),
            ("top", "SECTION_TOP"),
            ("right", "SECTION_RIGHT"),
        ):
            proj_polys = project_section_polylines(polys, view)
            for poly in proj_polys:
                if len(poly) >= 2:
                    msp.add_lwpolyline(poly, dxfattribs={"layer": layer})
            if not proj_polys:
                for p1, p2 in project_section_segments(segs, view):
                    msp.add_line(p1, p2, dxfattribs={"layer": layer})

    # Per-instance layers (optional)
    if include_per_instance and meshes:
        for mesh in meshes:
            # Derive a clean instance name from the mesh name
            raw = mesh.name or "inst"
            if raw.endswith("_world"):
                raw = raw[: -len("_world")]
            if raw.endswith("_exploded"):
                raw = raw[: -len("_exploded")]
            # Sanitize for DXF layer names (alphanumeric + underscore)
            clean = "".join(c if c.isalnum() or c == "_" else "_" for c in raw).strip("_") or "inst"
            prefix = f"INST_{clean}"

            # Orthographic edges per view
            for view, suffix in (("front", "FRONT"), ("top", "TOP"), ("right", "RIGHT")):
                layer = f"{prefix}_{suffix}"
                if layer not in doc.layers:
                    doc.layers.add(layer)
                for p1, p2 in _project_ortho_edges(mesh, view):
                    msp.add_line(p1, p2, dxfattribs={"layer": layer})

            # Section for this instance (one layer; projected to front by default, or multi if desired)
            sec_layer = f"{prefix}_SECTION"
            if sec_layer not in doc.layers:
                doc.layers.add(sec_layer)
            segs = slice_mesh_with_plane(mesh)
            polys = chain_section_segments(segs)
            # Project section to front view for the per-instance section layer
            proj_polys = project_section_polylines(polys, "front")
            for poly in proj_polys:
                if len(poly) >= 2:
                    msp.add_lwpolyline(poly, dxfattribs={"layer": sec_layer})
            if not proj_polys:
                for p1, p2 in project_section_segments(segs, "front"):
                    msp.add_line(p1, p2, dxfattribs={"layer": sec_layer})

    Path(path).parent.mkdir(parents=True, exist_ok=True)
    doc.saveas(path)
    return path
