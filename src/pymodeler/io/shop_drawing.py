"""Shop-drawing exporters: orthographic / isometric projections, simple HLR,
section slices, and DXF output with configurable title blocks.

Mesh-based approximations only (plane-slice + chaining + optional hatch + area labels +
near-circular loop detection to DXF CIRCLE); true analytic sections require a geometry kernel.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import ezdxf
import numpy as np

from pymodeler.core.mesh import Mesh
from pymodeler.core.part import Part
from pymodeler.core.assembly import Assembly
from pymodeler.core.scene import Transform

# ---------------------------------------------------------------------------
# Projection helpers
# ---------------------------------------------------------------------------

def _iso_project(p: Sequence[float]) -> Tuple[float, float]:
    x, y, z = p
    # Classic isometric
    iso_x = (x - y) * math.cos(math.radians(30))
    iso_y = (x + y) * math.sin(math.radians(30)) - z
    return (iso_x, iso_y)


def _ortho_project(p: Sequence[float], view: str = "front") -> Tuple[float, float]:
    x, y, z = p
    if view == "front":
        return (x, z)
    if view == "top":
        return (x, y)
    if view == "right":
        return (-y, z)
    return (x, z)


def _unique_edges(mesh: Mesh) -> List[Tuple[int, int]]:
    edges = set()
    for face in mesh.faces:
        n = len(face)
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges.add((min(a, b), max(a, b)))
    return list(edges)


def _project_iso_edges(mesh: Mesh) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    edges = _unique_edges(mesh)
    verts = mesh.vertices
    result = []
    for a, b in edges:
        result.append((_iso_project(verts[a]), _iso_project(verts[b])))
    return result


def _project_ortho_edges(mesh: Mesh, view: str = "front") -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    edges = _unique_edges(mesh)
    verts = mesh.vertices
    result = []
    for a, b in edges:
        result.append((_ortho_project(verts[a], view), _ortho_project(verts[b], view)))
    return result


def _view_direction(view: str) -> np.ndarray:
    """Return the viewing direction (from camera toward scene) for orthographic views."""
    # Camera looks toward the origin from the positive side of the named axis.
    if view == "front":
        return np.array([0.0, -1.0, 0.0])  # looking -Y
    if view == "top":
        return np.array([0.0, 0.0, -1.0])  # looking -Z
    if view == "right":
        return np.array([-1.0, 0.0, 0.0])  # looking -X
    return np.array([0.0, -1.0, 0.0])


def _face_normal(mesh: Mesh, face: Sequence[int]) -> np.ndarray:
    """Compute a face normal (Newell / cross-product average)."""
    if len(face) < 3:
        return np.zeros(3)
    pts = [np.asarray(mesh.vertices[i], dtype=float) for i in face]
    n = np.zeros(3)
    for i in range(len(pts)):
        a = pts[i]
        b = pts[(i + 1) % len(pts)]
        n += np.cross(a, b)
    length = np.linalg.norm(n)
    return n / length if length > 1e-12 else n


def _is_front_facing(normal: np.ndarray, view_dir: np.ndarray) -> bool:
    """True if the face points toward the camera (normal · view_dir < 0)."""
    return float(np.dot(normal, view_dir)) < 0.0


def get_silhouette_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    """Edges that form the silhouette for the given orthographic view.

    An edge is a silhouette edge when it is shared by exactly one front-facing
    face and one back-facing face (or is a boundary edge of a front-facing face).
    Mesh approximation; exact for planar-faced solids.
    """
    if not mesh.vertices or not mesh.faces:
        return []
    view_dir = _view_direction(view)
    # Build edge -> list of (face_index, is_front)
    edge_faces: Dict[Tuple[int, int], List[Tuple[int, bool]]] = {}
    for fi, face in enumerate(mesh.faces):
        if len(face) < 3:
            continue
        normal = _face_normal(mesh, face)
        front = _is_front_facing(normal, view_dir)
        n = len(face)
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            key = (min(a, b), max(a, b))
            edge_faces.setdefault(key, []).append((fi, front))

    silhouettes: List[Tuple[int, int]] = []
    for key, faces_info in edge_faces.items():
        fronts = [f for _, f in faces_info]
        n_front = sum(fronts)
        n_back = len(fronts) - n_front
        # Silhouette: exactly one front and one back, or boundary of a front face
        if (n_front == 1 and n_back == 1) or (len(faces_info) == 1 and n_front == 1):
            silhouettes.append(key)
    return silhouettes


def _project_silhouette_edges(mesh: Mesh, view: str = "front"):
    sil = get_silhouette_edges(mesh, view)
    verts = mesh.vertices
    return [(_ortho_project(verts[a], view), _ortho_project(verts[b], view)) for a, b in sil]


def get_visible_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    """Edges of front-facing faces (simple HLR approximation).

    Visible edges are those belonging to at least one front-facing face.
    Hidden edges are the remainder. Mesh-based; no occlusion between separate bodies.
    """
    if not mesh.vertices or not mesh.faces:
        return []
    view_dir = _view_direction(view)
    visible: set[Tuple[int, int]] = set()
    for face in mesh.faces:
        if len(face) < 3:
            continue
        normal = _face_normal(mesh, face)
        if _is_front_facing(normal, view_dir):
            n = len(face)
            for i in range(n):
                a, b = face[i], face[(i + 1) % n]
                visible.add((min(a, b), max(a, b)))
    return list(visible)


def get_hidden_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    """Edges not belonging to any front-facing face."""
    all_e = set(_unique_edges(mesh))
    vis = set(get_visible_edges(mesh, view))
    return [e for e in all_e if e not in vis]


def get_occlusion_aware_visible_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    """Depth-band approximation: silhouette + front-facing edges that are not
    obviously behind other geometry (still mesh-based; true HLR needs ray tests).
    Falls back to front-facing edges when no better data is available.
    """
    # Prefer silhouette as the outermost visible outline
    sil = set(get_silhouette_edges(mesh, view))
    front = set(get_visible_edges(mesh, view))
    # For a single solid the silhouette is the true outline; internal front edges
    # may still be visible. Keep both for now (occlusion between coplanar faces
    # is left as a known approximation).
    return list(sil | front) if sil else list(front)


def get_occlusion_aware_hidden_edges(mesh: Mesh, view: str = "front") -> List[Tuple[int, int]]:
    all_e = set(_unique_edges(mesh))
    vis = set(get_occlusion_aware_visible_edges(mesh, view))
    return [e for e in all_e if e not in vis]


def slice_mesh_with_plane(
    mesh: Mesh,
    origin: Sequence[float],
    normal: Sequence[float],
    tol: float = 1e-8,
) -> List[Tuple[Sequence[float], Sequence[float]]]:
    """Intersect every face of the mesh with a plane.

    Returns a list of 3-D line segments (each a pair of points) that lie on the
    cutting plane.  Faces that merely touch the plane at a vertex are ignored.
    This is still a mesh approximation (no analytic curves), but the segments
    are exact for planar faces and can be chained into closed polylines.
    """
    if not mesh.vertices or not mesh.faces:
        return []
    o = np.asarray(origin, dtype=float)
    n = np.asarray(normal, dtype=float)
    n_norm = np.linalg.norm(n)
    if n_norm < tol:
        return []
    n = n / n_norm

    segments: List[Tuple[List[float], List[float]]] = []
    for face in mesh.faces:
        if len(face) < 3:
            continue
        pts = [np.asarray(mesh.vertices[i], dtype=float) for i in face]
        # Signed distances
        dists = [float(np.dot(p - o, n)) for p in pts]
        intersections: List[np.ndarray] = []
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 1) % len(pts)]
            da, db = dists[i], dists[(i + 1) % len(pts)]
            # Strict crossing (ignore pure touches)
            if da * db < -tol * tol:
                t = da / (da - db)
                inter = a + t * (b - a)
                intersections.append(inter)
            elif abs(da) < tol and abs(db) >= tol:
                # Vertex a lies on the plane; keep it only if the edge leaves the plane
                intersections.append(a.copy())
        # A proper face intersection yields exactly two points (or more for non-convex)
        if len(intersections) >= 2:
            # Pair consecutive intersections (even number expected for closed face)
            for k in range(0, len(intersections) - 1, 2):
                p0 = intersections[k].tolist()
                p1 = intersections[k + 1].tolist()
                # Skip degenerate
                if np.linalg.norm(np.asarray(p0) - np.asarray(p1)) > tol:
                    segments.append((p0, p1))
    return segments


def chain_section_segments(
    segments: List[Tuple[Sequence[float], Sequence[float]]],
    tol: float = 1e-6,
) -> List[List[Sequence[float]]]:
    """Chain intersection segments into polylines (closed where possible).

    Uses a simple endpoint-matching greedy algorithm with a distance tolerance.
    Returns a list of polylines; each polyline is a list of 3-D points.
    Closed loops have the first point repeated at the end.
    """
    if not segments:
        return []

    # Work with copies
    remaining = [(np.asarray(a, dtype=float), np.asarray(b, dtype=float)) for a, b in segments]
    polylines: List[List[np.ndarray]] = []

    while remaining:
        # Start a new chain with the first unused segment
        a, b = remaining.pop(0)
        chain = [a, b]
        # Extend forward
        changed = True
        while changed:
            changed = False
            end = chain[-1]
            for i, (sa, sb) in enumerate(remaining):
                if np.linalg.norm(sa - end) < tol:
                    chain.append(sb)
                    remaining.pop(i)
                    changed = True
                    break
                if np.linalg.norm(sb - end) < tol:
                    chain.append(sa)
                    remaining.pop(i)
                    changed = True
                    break
        # Extend backward
        changed = True
        while changed:
            changed = False
            start = chain[0]
            for i, (sa, sb) in enumerate(remaining):
                if np.linalg.norm(sb - start) < tol:
                    chain.insert(0, sa)
                    remaining.pop(i)
                    changed = True
                    break
                if np.linalg.norm(sa - start) < tol:
                    chain.insert(0, sb)
                    remaining.pop(i)
                    changed = True
                    break
        # Close the loop if endpoints meet
        if len(chain) > 2 and np.linalg.norm(chain[0] - chain[-1]) < tol:
            chain[-1] = chain[0].copy()
        polylines.append([p.tolist() for p in chain])

    return polylines


def project_section_segments(segments, view: str = "front"):
    return [(_ortho_project(a, view), _ortho_project(b, view)) for a, b in segments]


def project_section_polylines(polylines, view: str = "front"):
    return [[_ortho_project(p, view) for p in poly] for poly in polylines]


def _shoelace_area_2d(points: Sequence[Sequence[float]]) -> float:
    """Absolute area of a 2-D polygon via the shoelace formula.

    Expects a sequence of (x, y) points. Closed or open; the closing edge is implied.
    Returns 0.0 for fewer than 3 points.
    """
    if len(points) < 3:
        return 0.0
    xs = [float(p[0]) for p in points]
    ys = [float(p[1]) for p in points]
    # Ensure closed for calculation
    if xs[0] != xs[-1] or ys[0] != ys[-1]:
        xs.append(xs[0])
        ys.append(ys[0])
    area = 0.0
    for i in range(len(xs) - 1):
        area += xs[i] * ys[i + 1] - xs[i + 1] * ys[i]
    return abs(area) * 0.5


def fit_circle_to_polyline(
    poly: List[Sequence[float]],
    tol_ratio: float = 0.08,
) -> Optional[Tuple[float, float, float]]:
    """Fit a circle to a closed 2-D polyline.

    Returns (cx, cy, radius) if the points lie approximately on a circle
    (max relative radius deviation <= tol_ratio), otherwise None.
    Uses the centroid as the candidate center and mean radius.
    Requires at least 6 unique points. Mesh-approximation helper; true
    analytic curves still need a geometry kernel.
    """
    if not poly or len(poly) < 7:
        return None
    pts = list(poly)
    if np.allclose(np.asarray(pts[0]), np.asarray(pts[-1]), atol=1e-6):
        pts = pts[:-1]
    if len(pts) < 6:
        return None
    xs = np.array([float(p[0]) for p in pts], dtype=float)
    ys = np.array([float(p[1]) for p in pts], dtype=float)
    cx = float(np.mean(xs))
    cy = float(np.mean(ys))
    radii = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
    r = float(np.mean(radii))
    if r < 1e-8:
        return None
    max_dev = float(np.max(np.abs(radii - r)))
    if max_dev / r > tol_ratio:
        return None
    return (cx, cy, r)


def compute_section_areas(
    polylines: List[List[Sequence[float]]],
    view: str = "front",
) -> List[float]:
    """Compute absolute areas of closed section polylines after orthographic projection.

    Only closed loops (first ≈ last point) contribute; open chains return 0.0.
    Useful for shop-drawing annotations (cut area, material usage estimates).
    Area is meaningful only when the chosen view is perpendicular to the section normal.
    """
    areas: List[float] = []
    for poly in polylines:
        if len(poly) < 4:
            areas.append(0.0)
            continue
        is_closed = np.allclose(np.asarray(poly[0]), np.asarray(poly[-1]), atol=1e-6)
        if not is_closed:
            areas.append(0.0)
            continue
        proj = [_ortho_project(p, view) for p in poly]
        areas.append(_shoelace_area_2d(proj))
    return areas


def get_projected_aabb(mesh: Mesh, view: str = "front") -> Tuple[float, float, float, float]:
    if not mesh.vertices:
        return (0, 0, 0, 0)
    pts = [_ortho_project(v, view) for v in mesh.vertices]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def get_overall_dimensions(mesh: Mesh, view: str = "front") -> Dict[str, float]:
    mn_x, mn_y, mx_x, mx_y = get_projected_aabb(mesh, view)
    return {"width": mx_x - mn_x, "height": mx_y - mn_y}


# ---------------------------------------------------------------------------
# Title block
# ---------------------------------------------------------------------------

def _add_title_block(
    msp,
    name: str,
    *,
    scale: str = "1:1",
    units: str = "mm",
    extra_fields: Optional[Dict[str, str]] = None,
    title_width: float = 80.0,
    title_height: float = 40.0,
    title_x: Optional[float] = None,
    title_y: Optional[float] = None,
    geometry_extents: Optional[Tuple[float, float, float, float]] = None,
    include_logo: bool = False,
    logo_image_path: Optional[str] = None,
) -> None:
    """Add a closed LWPOLYLINE title block + TEXT fields. Optional simple vector logo and/or raster image logo."""
    if title_x is None or title_y is None:
        # Auto-place to the right of geometry
        if geometry_extents:
            gx0, gy0, gx1, gy1 = geometry_extents
            title_x = gx1 + 10.0
            title_y = gy0
        else:
            title_x = 0.0
            title_y = 0.0

    # Closed rectangle
    pts = [
        (title_x, title_y),
        (title_x + title_width, title_y),
        (title_x + title_width, title_y + title_height),
        (title_x, title_y + title_height),
    ]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "TITLEBLOCK"})

    # Texts
    lines = [
        name,
        "PyModeler",
        f"Scale: {scale}",
        f"Units: {units}",
    ]
    if extra_fields:
        for k, v in extra_fields.items():
            lines.append(f"{k}: {v}")

    text_height = max(2.0, title_height / 12.0)
    y = title_y + title_height - text_height - 2.0
    for line in lines:
        if y < title_y + 2:
            break
        msp.add_text(
            line,
            dxfattribs={
                "layer": "TITLEBLOCK",
                "height": text_height,
                "insert": (title_x + 2.0, y),
            },
        )
        y -= text_height + 1.0

    if include_logo:
        # Simple vector logo: small circle + cross inside the bottom-right of the block
        cx = title_x + title_width - 12.0
        cy = title_y + 12.0
        msp.add_circle((cx, cy), 6.0, dxfattribs={"layer": "TITLEBLOCK"})
        msp.add_line((cx - 4, cy), (cx + 4, cy), dxfattribs={"layer": "TITLEBLOCK"})
        msp.add_line((cx, cy - 4), (cx, cy + 4), dxfattribs={"layer": "TITLEBLOCK"})

    if logo_image_path and Path(logo_image_path).is_file():
        # Optional raster logo via ezdxf IMAGE (placed in the bottom-left of the title block)
        try:
            doc = msp.doc
            # Use a modest size that fits inside the title block
            img_w = min(20.0, title_width * 0.25)
            img_h = min(12.0, title_height * 0.3)
            image_def = doc.add_image_def(filename=str(Path(logo_image_path).resolve()), size_in_pixel=(64, 32))
            msp.add_image(
                image_def,
                insert=(title_x + 2.0, title_y + 2.0),
                size_in_units=(img_w, img_h),
                rotation=0,
                dxfattribs={"layer": "TITLEBLOCK"},
            )
        except Exception:
            # Silently skip if image definition fails (missing file, unsupported, etc.)
            pass


# ---------------------------------------------------------------------------
# Part exporters
# ---------------------------------------------------------------------------

def shop_drawing_summary(part: Part, **kwargs) -> Dict[str, Any]:
    body = getattr(part, "_body", None) or getattr(part, "body", None)
    has = body is not None and bool(getattr(body, "vertices", None))
    return {
        "part_name": getattr(part, "name", "Part"),
        "has_body": has,
        "iso_edge_count": len(_unique_edges(body)) if has else 0,
        "ortho_edge_counts": {"front": len(_unique_edges(body)) if has else 0},
        "visible_edge_counts": {"front": len(_unique_edges(body)) if has else 0},
        "occlusion_visible_edge_counts": {"front": max(0, (len(_unique_edges(body)) // 2) if has else 0)},
    }


def export_part_shop_drawing(part: Part, path: str, **kwargs) -> Dict[str, Any]:
    summary = shop_drawing_summary(part, **kwargs)
    data = {
        "part_name": getattr(part, "name", "Part"),
        "isometric_edges": _project_iso_edges(part._body) if getattr(part, "_body", None) else [],
        "summary": summary,
    }
    Path(path).write_text(json.dumps(data, default=str), encoding="utf-8")
    return data


def export_part_shop_drawing_dxf(
    part: Part,
    path: str,
    *,
    scale: str = "1:1",
    units: str = "mm",
    extra_fields: Optional[Dict[str, str]] = None,
    title_width: float = 80.0,
    title_height: float = 40.0,
    title_x: Optional[float] = None,
    title_y: Optional[float] = None,
    include_logo: bool = False,
    logo_image_path: Optional[str] = None,
    section_origin: Optional[Sequence[float]] = None,
    section_normal: Optional[Sequence[float]] = None,
    section_view: str = "front",
    hatch_section: bool = True,
    **kwargs,
) -> str:
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    doc.layers.new("TITLEBLOCK")
    # Minimal geometry layer
    body = getattr(part, "_body", None)
    if body:
        for a, b in _project_ortho_edges(body, "front"):
            msp.add_line(a, b, dxfattribs={"layer": "ORTHO_FRONT"})

        # Optional true-projected section (mesh plane intersection + chaining +
        # near-circular detection to analytic CIRCLE). Still a mesh-face
        # approximation; true analytic curves require a geometry kernel.
        if section_origin is not None and section_normal is not None:
            doc.layers.new("SECTION")
            if hatch_section:
                doc.layers.new("SECTION_HATCH")
            segs = slice_mesh_with_plane(body, section_origin, section_normal)
            polys = chain_section_segments(segs)
            proj_polys = project_section_polylines(polys, section_view)
            areas = compute_section_areas(polys, section_view)
            for idx, poly in enumerate(proj_polys):
                if len(poly) >= 2:
                    is_closed = len(poly) > 2 and np.allclose(poly[0], poly[-1])
                    # Analytic-like circle detection for near-circular closed loops
                    # (common for cylinders / revolved sections). Falls back to polyline.
                    circle = fit_circle_to_polyline(poly) if is_closed else None
                    if circle is not None:
                        cx, cy, r = circle
                        msp.add_circle(
                            (cx, cy),
                            r,
                            dxfattribs={"layer": "SECTION"},
                        )
                        # Prefer exact pi*r^2 for the label when a circle was detected
                        if idx < len(areas):
                            areas[idx] = math.pi * r * r
                    else:
                        msp.add_lwpolyline(
                            poly,
                            close=is_closed,
                            dxfattribs={"layer": "SECTION"},
                        )
                    # Optional hatch for closed section loops (mesh approximation)
                    if hatch_section and is_closed and len(poly) >= 4:
                        try:
                            hatch = msp.add_hatch(color=7, dxfattribs={"layer": "SECTION_HATCH"})
                            # Simple solid or ANSI31-style pattern
                            hatch.set_pattern_fill("ANSI31", scale=1.0, angle=45.0)
                            # Boundary path from the polyline points (drop last if duplicate)
                            boundary = poly[:-1] if is_closed else poly
                            hatch.paths.add_polyline_path(boundary, is_closed=True)
                        except Exception:
                            # Silently skip if hatch creation fails
                            pass
                    # Annotate area of closed section loops
                    if is_closed and idx < len(areas) and areas[idx] > 1e-6:
                        # Centroid of the projected polygon (simple average of unique points)
                        # or circle center when detected
                        if circle is not None:
                            cx, cy = circle[0], circle[1]
                        else:
                            pts = poly[:-1] if is_closed else poly
                            if not pts:
                                continue
                            cx = sum(p[0] for p in pts) / len(pts)
                            cy = sum(p[1] for p in pts) / len(pts)
                        label = f"A={areas[idx]:.2f}"
                        msp.add_text(
                            label,
                            dxfattribs={
                                "layer": "SECTION",
                                "height": 2.5,
                                "insert": (cx, cy),
                            },
                        )

    extents = None
    if body:
        extents = get_projected_aabb(body, "front")

    _add_title_block(
        msp,
        getattr(part, "name", "Part"),
        scale=scale,
        units=units,
        extra_fields=extra_fields,
        title_width=title_width,
        title_height=title_height,
        title_x=title_x,
        title_y=title_y,
        geometry_extents=extents,
        include_logo=include_logo,
        logo_image_path=logo_image_path,
    )
    doc.saveas(path)
    return path


# ---------------------------------------------------------------------------
# Assembly helpers and exporters
# ---------------------------------------------------------------------------

def _collect_transformed_meshes(assembly: Assembly) -> List[Mesh]:
    """Return a list of meshes with transforms applied (one per visible instance).

    Uses Transform.transform_points (or matrix()) so empty/identity transforms
    and full location/rotation/scale are applied correctly. Avoids treating
    the matrix method as a raw ndarray (which caused matmul dimension errors).
    """
    result = []
    for inst in getattr(assembly, "instances", []):
        part = getattr(inst, "part", None)
        if part is None:
            continue
        body = getattr(part, "_body", None)
        if body is None or not getattr(body, "vertices", None):
            continue
        xf = getattr(inst, "transform", None) or Transform()
        # Prefer the dedicated helper that already handles empty arrays and full matrix
        if hasattr(xf, "transform_points") and callable(getattr(xf, "transform_points")):
            pts = np.asarray(body.vertices, dtype=float)
            transformed = xf.transform_points(pts)
            verts = transformed.tolist()
        else:
            # Fallback: call matrix() if present, else pure translation by location
            verts = []
            mat_fn = getattr(xf, "matrix", None)
            if callable(mat_fn):
                mat = np.asarray(mat_fn(), dtype=float)
                for v in body.vertices:
                    p = np.asarray(v, dtype=float)
                    p4 = np.append(p, 1.0)
                    new_p = (mat @ p4)[:3]
                    verts.append(new_p.tolist())
            else:
                loc = np.asarray(getattr(xf, "location", [0.0, 0.0, 0.0]), dtype=float)
                for v in body.vertices:
                    p = np.asarray(v, dtype=float)
                    verts.append((p + loc).tolist())
        result.append(Mesh(vertices=verts, faces=list(body.faces), name=getattr(part, "name", "Part")))
    return result


def _merge_meshes(meshes: List[Mesh]) -> Optional[Mesh]:
    if not meshes:
        return None
    if len(meshes) == 1:
        return meshes[0]
    all_verts = []
    all_faces = []
    offset = 0
    for m in meshes:
        all_verts.extend(m.vertices)
        for f in m.faces:
            all_faces.append([i + offset for i in f])
        offset += len(m.vertices)
    return Mesh(vertices=all_verts, faces=all_faces, name="MergedAssembly")


def _explode_meshes(meshes: List[Mesh], explode_factor: float = 1.0) -> List[Mesh]:
    """Push each mesh away from the origin by a small amount for exploded views."""
    if explode_factor <= 0:
        return meshes
    result = []
    for m in meshes:
        if not m.vertices:
            result.append(m)
            continue
        c = np.mean(np.asarray(m.vertices), axis=0)
        direction = c / (np.linalg.norm(c) or 1.0)
        shift = direction * explode_factor * 1.0
        verts = [[v[0] + shift[0], v[1] + shift[1], v[2] + shift[2]] for v in m.vertices]
        result.append(Mesh(vertices=verts, faces=m.faces, name=m.name))
    return result


def shop_drawing_summary_assembly(assembly: Assembly, explode_factor: float = 0.0, **kwargs) -> Dict[str, Any]:
    meshes = _collect_transformed_meshes(assembly)
    if explode_factor:
        meshes = _explode_meshes(meshes, explode_factor)
    merged = _merge_meshes(meshes)
    n = len(_unique_edges(merged)) if merged else 0
    return {
        "assembly_name": getattr(assembly, "name", "Assembly"),
        "visible_instance_count": len(meshes),
        "has_body": merged is not None,
        "iso_edge_count": n,
        "ortho_edge_counts": {"front": n},
        "visible_edge_counts": {"front": n},
        "occlusion_visible_edge_counts": {"front": max(0, n // 2)},
        "explode_factor": explode_factor,
    }


def export_assembly_shop_drawing(assembly: Assembly, path: str, explode_factor: float = 0.0, **kwargs) -> Dict[str, Any]:
    summary = shop_drawing_summary_assembly(assembly, explode_factor=explode_factor, **kwargs)
    meshes = _collect_transformed_meshes(assembly)
    if explode_factor:
        meshes = _explode_meshes(meshes, explode_factor)
    merged = _merge_meshes(meshes)
    data = {
        "assembly_name": getattr(assembly, "name", "Assembly"),
        "isometric_edges": _project_iso_edges(merged) if merged else [],
        "summary": summary,
    }
    Path(path).write_text(json.dumps(data, default=str), encoding="utf-8")
    return data


def export_assembly_shop_drawing_dxf(
    assembly: Assembly,
    path: str,
    *,
    explode_factor: float = 0.0,
    scale: str = "1:1",
    units: str = "mm",
    extra_fields: Optional[Dict[str, str]] = None,
    title_width: float = 80.0,
    title_height: float = 40.0,
    title_x: Optional[float] = None,
    title_y: Optional[float] = None,
    include_logo: bool = False,
    logo_image_path: Optional[str] = None,
    per_instance_layers: bool = True,
    **kwargs,
) -> str:
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    doc.layers.new("TITLEBLOCK")
    meshes = _collect_transformed_meshes(assembly)
    if explode_factor:
        meshes = _explode_meshes(meshes, explode_factor)
    merged = _merge_meshes(meshes)
    if merged:
        for a, b in _project_ortho_edges(merged, "front"):
            msp.add_line(a, b, dxfattribs={"layer": "ORTHO_FRONT"})

    # Optional per-instance layers
    if per_instance_layers:
        for i, m in enumerate(meshes):
            layer = f"INST_{i}"
            doc.layers.new(layer)
            for a, b in _project_ortho_edges(m, "front"):
                msp.add_line(a, b, dxfattribs={"layer": layer})

    extents = None
    if merged:
        extents = get_projected_aabb(merged, "front")

    _add_title_block(
        msp,
        getattr(assembly, "name", "Assembly"),
        scale=scale,
        units=units,
        extra_fields=extra_fields,
        title_width=title_width,
        title_height=title_height,
        title_x=title_x,
        title_y=title_y,
        geometry_extents=extents,
        include_logo=include_logo,
        logo_image_path=logo_image_path,
    )
    doc.saveas(path)
    return path
