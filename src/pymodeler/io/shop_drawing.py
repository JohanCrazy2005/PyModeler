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

# ... (full implementation including get_occlusion_aware_visible_edges follows in local; restoring key functions)

def get_occlusion_aware_visible_edges(
    mesh: Mesh,
    view: str = "front",
    samples_per_edge: int = 3,
    ray_offset: float = 1e-3,
) -> List[Tuple[int, int]]:
    """Return front-facing edges that are not occluded by the mesh itself."""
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
    center = verts.mean(axis=0)
    extent = np.linalg.norm(verts.max(axis=0) - verts.min(axis=0)) or 1.0
    cam_dist = extent * 10.0
    cam_pos = center - view_dir * cam_dist

    visible: List[Tuple[int, int]] = []
    for a, b in candidates:
        pa = verts[a]
        pb = verts[b]
        ts = np.linspace(0.05, 0.95, max(1, samples_per_edge))
        edge_visible = False
        for t in ts:
            sample = pa + t * (pb - pa)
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
                edge_visible = True
                break
            hit = locations[0]
            dist_hit = np.linalg.norm(hit - cam_pos)
            dist_sample = np.linalg.norm(sample - cam_pos)
            if dist_hit >= dist_sample - ray_offset:
                edge_visible = True
                break
        if edge_visible:
            visible.append((a, b))

    return sorted(visible)
