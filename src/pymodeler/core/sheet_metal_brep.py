"""Optional CadQuery B-Rep bridge for sheet-metal linear-chain unfold and folded solids.

Pure-Python flat length and path construction always available.
When CadQuery is installed, attempts true constant-thickness swept solid
using centerline path (lineTo + radiusArc) + rectangular profile.
Graceful fallback if CadQuery missing or sweep fails.
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

try:
    import cadquery as cq
    _CADQUERY_AVAILABLE = True
except ImportError:  # pragma: no cover
    cq = None  # type: ignore
    _CADQUERY_AVAILABLE = False

from .sheet_metal import bend_allowance, compute_flat_length, generate_flat_pattern_polyline


def is_cadquery_available() -> bool:
    return _CADQUERY_AVAILABLE


def _neutral_radius(bend_radius: float, thickness: float, k_factor: float) -> float:
    return bend_radius + k_factor * thickness


def compute_centerline_path_points(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float = 0.33,
    samples_per_bend: int = 4,
) -> List[Tuple[float, float]]:
    """Build accurate 2D centerline points for a linear chain (for path or visualization).

    Arc endpoints use exact polar math: r_n * (sin θ, 1 - cos θ) rotated by current heading.
    This improves multi-bend accuracy over simple chord approximations.
    """
    pts: List[Tuple[float, float]] = [(0.0, 0.0)]
    x, y = 0.0, 0.0
    heading = 0.0  # degrees
    r_n = _neutral_radius(bend_radius, thickness, k_factor)
    n_bends = len(bend_angles_deg)

    for i, fl in enumerate(flange_lengths):
        # straight flange along current heading
        rad = math.radians(heading)
        x += fl * math.cos(rad)
        y += fl * math.sin(rad)
        pts.append((x, y))

        if i < n_bends:
            ang = bend_angles_deg[i]
            # sample the arc for smoother path if needed, but always exact end
            steps = max(samples_per_bend, 2)
            for s in range(1, steps + 1):
                frac = s / steps
                local_ang = ang * frac
                end_ang = math.radians(local_ang)
                # local arc offset (neutral axis, assuming bend in plane)
                arc_x = r_n * math.sin(end_ang)
                arc_y = r_n * (1.0 - math.cos(end_ang))
                # rotate by current heading
                rx = arc_x * math.cos(rad) - arc_y * math.sin(rad)
                ry = arc_x * math.sin(rad) + arc_y * math.cos(rad)
                pts.append((x + rx, y + ry))
            # exact end point (already included by last sample, but ensure)
            end_ang = math.radians(ang)
            end_ax = r_n * math.sin(end_ang)
            end_ay = r_n * (1.0 - math.cos(end_ang))
            rx = end_ax * math.cos(rad) - end_ay * math.sin(rad)
            ry = end_ax * math.sin(rad) + end_ay * math.cos(rad)
            x += rx
            y += ry
            heading += ang
            # update rad for next
            rad = math.radians(heading)
            if pts[-1] != (x, y):
                pts.append((x, y))

    return pts


def unfold_linear_chain(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float = 0.33,
    width: float = 50.0,
    make_flat_plate: bool = False,
) -> Dict[str, Any]:
    """Always-correct flat length via bend allowance. Optional flat plate solid if CadQuery present."""
    flat_len = compute_flat_length(flange_lengths, bend_angles_deg, thickness, bend_radius, k_factor)
    result: Dict[str, Any] = {
        "flat_length": flat_len,
        "thickness": thickness,
        "width": width,
        "cadquery_available": _CADQUERY_AVAILABLE,
        "flat_plate": None,
        "error": None,
    }
    if _CADQUERY_AVAILABLE and make_flat_plate and flat_len > 0 and width > 0 and thickness > 0:
        try:
            plate = cq.Workplane("XY").rect(flat_len, width).extrude(thickness)
            result["flat_plate"] = plate
            result["volume"] = plate.val().Volume() if hasattr(plate, "val") else None
        except Exception as e:  # pragma: no cover
            result["error"] = f"flat plate failed: {e}"
    return result


def build_folded_linear_chain_sweep(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float = 0.33,
    width: float = 50.0,
    verify_volume: bool = True,
    volume_tol: float = 0.05,
) -> Dict[str, Any]:
    """Construct centerline path + sweep rectangular profile for constant-thickness folded solid.

    Always returns correct flat_length (independent of CadQuery).
    When CadQuery available: builds path with refined arc end-points, sweeps rect(thickness, width)
    with isFrenet=True. Attempts volume verification against thickness * width * flat_length.
    Never raises; returns status dict.
    """
    flat_len = compute_flat_length(flange_lengths, bend_angles_deg, thickness, bend_radius, k_factor)
    expected_vol = thickness * width * flat_len if thickness > 0 and width > 0 and flat_len > 0 else 0.0

    result: Dict[str, Any] = {
        "flat_length": flat_len,
        "expected_volume": expected_vol,
        "thickness": thickness,
        "width": width,
        "cadquery_available": _CADQUERY_AVAILABLE,
        "swept": False,
        "solid": None,
        "volume": None,
        "volume_ok": None,
        "path_points": compute_centerline_path_points(
            flange_lengths, bend_angles_deg, thickness, bend_radius, k_factor
        ),
        "error": None,
    }

    if not _CADQUERY_AVAILABLE or flat_len <= 0 or thickness <= 0 or width <= 0:
        return result

    try:
        # Build path in XZ plane (typical for sheet metal upright)
        r_n = _neutral_radius(bend_radius, thickness, k_factor)
        path = cq.Workplane("XZ")
        x, z = 0.0, 0.0
        heading = 0.0
        path = path.moveTo(x, z)

        n_bends = len(bend_angles_deg)
        for i, fl in enumerate(flange_lengths):
            rad = math.radians(heading)
            dx = fl * math.cos(rad)
            dz = fl * math.sin(rad)
            x += dx
            z += dz
            path = path.lineTo(x, z)

            if i < n_bends:
                ang = bend_angles_deg[i]
                # Compute exact arc end point
                end_ang = math.radians(ang)
                arc_dx = r_n * math.sin(end_ang)
                arc_dz = r_n * (1.0 - math.cos(end_ang))
                # Rotate by current heading
                rx = arc_dx * math.cos(rad) - arc_dz * math.sin(rad)
                rz = arc_dx * math.sin(rad) + arc_dz * math.cos(rad)
                end_x = x + rx
                end_z = z + rz
                # radiusArc: sign of radius controls direction (positive = CCW for positive ang)
                rad_sign = r_n if ang >= 0 else -r_n
                path = path.radiusArc((end_x, end_z), rad_sign)
                x, z = end_x, end_z
                heading += ang

        # Profile: rect(thickness, width) centered, swept with Frenet
        profile = cq.Workplane("XY").rect(thickness, width)
        # Position profile at start
        solid = profile.sweep(path, isFrenet=True, makeSolid=True)
        result["solid"] = solid
        result["swept"] = True

        # Volume verification
        if verify_volume and expected_vol > 0:
            try:
                vol = solid.val().Volume()
                result["volume"] = vol
                rel_err = abs(vol - expected_vol) / expected_vol
                result["volume_ok"] = rel_err <= volume_tol
                if not result["volume_ok"]:
                    result["error"] = f"volume mismatch: got {vol:.4f}, expected {expected_vol:.4f} (rel {rel_err:.3f})"
            except Exception as ve:  # pragma: no cover
                result["error"] = f"volume check failed: {ve}"
                result["volume_ok"] = False

    except Exception as e:
        result["error"] = f"sweep failed: {e}"
        result["swept"] = False
        # still keep path_points and flat_length

    return result


def get_brep_status() -> Dict[str, Any]:
    """Status helper for UI / Help menu."""
    return {
        "cadquery_available": _CADQUERY_AVAILABLE,
        "capabilities": [
            "linear-chain flat length (always)",
            "centerline path points with exact arc ends",
            "optional swept constant-thickness solid (CadQuery)",
            "volume verification vs thickness*width*flat_length",
            "pure-Python rectangular flat-pattern preview mesh (always)",
            "pure-Python shaped flat-pattern preview mesh following path (always)",
            "pure-Python multi-body shaped flat-preview meshes (stacked, always)",
        ],
    }


def make_flat_preview_mesh(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float = 0.33,
    width: float = 50.0,
    name: str = "FlatPreview",
) -> "Mesh":
    """Pure-Python rectangular flat-pattern preview mesh (always available).

    Creates a simple box of size flat_length (X) × width (Y) × thickness (Z).
    Useful for quick visual confirmation of unfold length without a geometry kernel.
    """
    from .mesh import Mesh  # local import to avoid circulars at module load

    flat_len = compute_flat_length(flange_lengths, bend_angles_deg, thickness, bend_radius, k_factor)
    if flat_len <= 0 or width <= 0 or thickness <= 0:
        # minimal valid mesh
        return Mesh(
            vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
            faces=[[0, 1, 2]],
            name=name,
            metadata={"flat_length": flat_len, "width": width, "thickness": thickness, "degenerate": True},
        )

    # Axis-aligned box centered at origin
    hx, hy, hz = flat_len / 2.0, width / 2.0, thickness / 2.0
    vertices = [
        [-hx, -hy, -hz],
        [hx, -hy, -hz],
        [hx, hy, -hz],
        [-hx, hy, -hz],
        [-hx, -hy, hz],
        [hx, -hy, hz],
        [hx, hy, hz],
        [-hx, hy, hz],
    ]
    # 12 triangles (two per face), consistent winding
    faces = [
        [0, 1, 2], [0, 2, 3],  # bottom
        [4, 6, 5], [4, 7, 6],  # top
        [0, 4, 5], [0, 5, 1],  # front
        [1, 5, 6], [1, 6, 2],  # right
        [2, 6, 7], [2, 7, 3],  # back
        [3, 7, 4], [3, 4, 0],  # left
    ]
    return Mesh(vertices=vertices, faces=faces, name=name, metadata={"flat_length": flat_len, "width": width, "thickness": thickness})


def make_shaped_flat_preview_mesh(
    flange_lengths: Sequence[float],
    bend_angles_deg: Sequence[float],
    thickness: float,
    bend_radius: float,
    k_factor: float = 0.33,
    width: float = 50.0,
    samples_per_bend: int = 6,
    name: str = "ShapedFlatPreview",
) -> "Mesh":
    """Pure-Python shaped flat-pattern preview mesh that follows the unfolded path.

    Builds a thin strip of the given width extruded by thickness, with the centerline
    following the true flat pattern (straight flanges + sampled bend arcs).
    Always available; no geometry kernel required. Schema-validated.
    """
    from .mesh import Mesh

    flat_len = compute_flat_length(flange_lengths, bend_angles_deg, thickness, bend_radius, k_factor)
    if flat_len <= 0 or width <= 0 or thickness <= 0 or not flange_lengths:
        return Mesh(
            vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
            faces=[[0, 1, 2]],
            name=name,
            metadata={"flat_length": flat_len, "width": width, "thickness": thickness, "degenerate": True},
        )

    # Centerline in XY
    pts = generate_flat_pattern_polyline(
        flange_lengths,
        bend_angles_deg,
        thickness=thickness,
        radius=bend_radius,
        k_factor=k_factor,
        samples_per_bend=samples_per_bend,
    )
    if len(pts) < 2:
        return Mesh(
            vertices=[[0, 0, 0], [1, 0, 0], [0, 1, 0]],
            faces=[[0, 1, 2]],
            name=name,
            metadata={"flat_length": flat_len, "degenerate": True},
        )

    half_w = width / 2.0
    half_t = thickness / 2.0
    vertices: List[List[float]] = []
    faces: List[List[int]] = []

    # For each centerline point, compute local perpendicular (in XY) and create left/right at ±half_w,
    # then top/bottom at ±half_t in Z.
    n = len(pts)
    for i, (cx, cy) in enumerate(pts):
        # Tangent direction
        if i == 0:
            dx = pts[1][0] - cx
            dy = pts[1][1] - cy
        elif i == n - 1:
            dx = cx - pts[i - 1][0]
            dy = cy - pts[i - 1][1]
        else:
            dx = pts[i + 1][0] - pts[i - 1][0]
            dy = pts[i + 1][1] - pts[i - 1][1]
        length = math.hypot(dx, dy) or 1.0
        # Perpendicular (rotate 90 deg)
        px, py = -dy / length, dx / length

        # Four vertices per centerline point: bottom-left, bottom-right, top-left, top-right
        bl = [cx - px * half_w, cy - py * half_w, -half_t]
        br = [cx + px * half_w, cy + py * half_w, -half_t]
        tl = [cx - px * half_w, cy - py * half_w, +half_t]
        tr = [cx + px * half_w, cy + py * half_w, +half_t]
        base = len(vertices)
        vertices.extend([bl, br, tl, tr])

        if i > 0:
            # Previous base
            prev = base - 4
            # Bottom face (quad → 2 tris)
            faces.append([prev + 0, prev + 1, base + 1])
            faces.append([prev + 0, base + 1, base + 0])
            # Top face
            faces.append([prev + 2, base + 2, base + 3])
            faces.append([prev + 2, base + 3, prev + 3])
            # Left side
            faces.append([prev + 0, base + 0, base + 2])
            faces.append([prev + 0, base + 2, prev + 2])
            # Right side
            faces.append([prev + 1, prev + 3, base + 3])
            faces.append([prev + 1, base + 3, base + 1])

    # Cap the ends (start and end)
    if n >= 2:
        # Start cap
        faces.append([0, 2, 3])
        faces.append([0, 3, 1])
        # End cap
        end = (n - 1) * 4
        faces.append([end + 0, end + 1, end + 3])
        faces.append([end + 0, end + 3, end + 2])

    return Mesh(
        vertices=vertices,
        faces=faces,
        name=name,
        metadata={
            "flat_length": flat_len,
            "width": width,
            "thickness": thickness,
            "shaped": True,
            "centerline_points": len(pts),
        },
    )


def make_multi_body_shaped_flat_preview_meshes(
    bodies: Sequence[dict],
    thickness: float,
    bend_radius: float,
    k_factor: float = 0.33,
    width: float = 50.0,
    samples_per_bend: int = 6,
    margin: float = 10.0,
    name_prefix: str = "MultiBodyShaped",
) -> List["Mesh"]:
    """Generate one shaped flat-preview mesh per linear-chain body, stacked in Y.

    Each body is a dict with 'flange_lengths' and 'bend_angles_deg'.
    Meshes are offset in Y so they do not overlap. Always pure-Python, schema-validated.
    Useful for multi-component / multi-body sheet-metal flat pattern previews.
    """
    from .mesh import Mesh

    meshes: List[Mesh] = []
    y_offset = 0.0
    for i, body in enumerate(bodies):
        fl = body.get("flange_lengths") or []
        angs = body.get("bend_angles_deg") or []
        mesh = make_shaped_flat_preview_mesh(
            flange_lengths=fl,
            bend_angles_deg=angs,
            thickness=thickness,
            bend_radius=bend_radius,
            k_factor=k_factor,
            width=width,
            samples_per_bend=samples_per_bend,
            name=f"{name_prefix}_{i}",
        )
        # Offset vertices in Y
        for v in mesh.vertices:
            v[1] += y_offset
        mesh.metadata["body_index"] = i
        mesh.metadata["y_offset"] = y_offset
        meshes.append(mesh)
        # Advance offset by approximate height + margin
        # Use width as rough height for linear chains that stay near X axis
        y_offset += width + margin
    return meshes
