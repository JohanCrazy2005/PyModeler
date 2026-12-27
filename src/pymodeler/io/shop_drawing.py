"""Shop-drawing helpers: isometric edge projection and mesh section slices.

Isometric view projects unique mesh edges with a classic 30° isometric transform
(x' = (x - z) * cos(30°), y' = y + (x + z) * sin(30°)).

Section views use a face-clip plane intersection that collects line segments
where faces cross the cutting plane (mid-plane by default). These are mesh
approximations; true analytic section geometry requires a B-Rep kernel.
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


def _project_iso_edges(mesh: Mesh) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Return projected unique edges as list of ((x1,y1), (x2,y2))."""
    edges = mesh.get_unique_edges()
    lines = []
    for a, b in edges:
        pa = _iso_project(mesh.vertices[a])
        pb = _iso_project(mesh.vertices[b])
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


def shop_drawing_summary(part: Part) -> Dict[str, Any]:
    """Return a lightweight summary of shop-drawing views for a part."""
    body = part.body
    summary: Dict[str, Any] = {
        "part_id": part.id,
        "part_name": part.name,
        "has_body": body is not None,
        "iso_edge_count": 0,
        "section_segment_count": 0,
        "notes": "Mesh-based isometric projection and mid-plane face-clip section. Analytic geometry requires a B-Rep kernel.",
    }
    if body is not None:
        summary["iso_edge_count"] = len(_project_iso_edges(body))
        summary["section_segment_count"] = len(slice_mesh_with_plane(body))
    return summary


def export_part_shop_drawing(part: Part, path: Optional[str] = None) -> Dict[str, Any]:
    """Generate shop-drawing data (isometric edges + section segments).

    If path is given, writes a simple JSON summary. Always returns the data dict.
    """
    import json
    from pathlib import Path

    body = part.body
    data: Dict[str, Any] = {
        "part_id": part.id,
        "part_name": part.name,
        "isometric_edges": [],
        "section_segments": [],
        "summary": shop_drawing_summary(part),
    }
    if body is not None:
        iso_lines = _project_iso_edges(body)
        data["isometric_edges"] = [
            {"p1": list(p1), "p2": list(p2)} for p1, p2 in iso_lines
        ]
        segs = slice_mesh_with_plane(body)
        data["section_segments"] = [
            {"p1": list(a), "p2": list(b)} for a, b in segs
        ]

    if path:
        Path(path).write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data
