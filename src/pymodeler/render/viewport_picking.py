"""Pure headless geometry helpers for viewport picking."""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import numpy as np


def extract_unique_edges(faces: List[List[int]]) -> List[Tuple[int, int]]:
    """Return unique undirected edges from a face list."""
    edges = set()
    for face in faces:
        n = len(face)
        for i in range(n):
            a, b = face[i], face[(i + 1) % n]
            edges.add(tuple(sorted((a, b))))
    return list(edges)


def hit_test_edges_along_ray(
    verts: np.ndarray,
    edges: List[Tuple[int, int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    tolerance: float = 0.35,
) -> List[Tuple[int, float]]:
    """Return list of (edge_index, distance) for edges near the ray, sorted by distance."""
    hits: List[Tuple[int, float]] = []
    ray_o = np.asarray(ray_o, dtype=np.float64)
    ray_d = np.asarray(ray_d, dtype=np.float64)
    dn = np.linalg.norm(ray_d)
    if dn < 1e-12:
        return hits
    ray_d = ray_d / dn
    for ei, (i, j) in enumerate(edges):
        a = np.asarray(verts[i], dtype=np.float64)
        b = np.asarray(verts[j], dtype=np.float64)
        ab = b - a
        ao = a - ray_o
        d1 = float(np.dot(ray_d, ab))
        d2 = float(np.dot(ab, ab))
        d3 = float(np.dot(ray_d, ao))
        d4 = float(np.dot(ab, ao))
        denom = d2 - d1 * d1
        if abs(denom) < 1e-12:
            s = 0.0
            t = d3
        else:
            s = (d1 * d3 - d4) / denom
            t = (d2 * d3 - d1 * d4) / denom
        s = max(0.0, min(1.0, s))
        if t < 0:
            t = 0.0
        closest_seg = a + s * ab
        closest_ray = ray_o + t * ray_d
        dist = float(np.linalg.norm(closest_seg - closest_ray))
        if dist < tolerance:
            hits.append((ei, dist))
    hits.sort(key=lambda h: h[1])
    return hits


def hit_test_faces_along_ray(
    verts: np.ndarray,
    faces: List[List[int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
) -> List[Tuple[int, float]]:
    """Ray-triangle hits sorted by distance. Fan-triangulates polygons."""
    hits: List[Tuple[int, float]] = []
    ray_d = np.asarray(ray_d, dtype=np.float64)
    ray_o = np.asarray(ray_o, dtype=np.float64)
    dn = np.linalg.norm(ray_d)
    if dn < 1e-12:
        return hits
    ray_d = ray_d / dn
    eps = 1e-8
    for fi, face in enumerate(faces):
        if len(face) < 3:
            continue
        v0 = np.asarray(verts[face[0]], dtype=np.float64)
        best_t = None
        for k in range(1, len(face) - 1):
            v1 = np.asarray(verts[face[k]], dtype=np.float64)
            v2 = np.asarray(verts[face[k + 1]], dtype=np.float64)
            e1 = v1 - v0
            e2 = v2 - v0
            pvec = np.cross(ray_d, e2)
            det = float(np.dot(e1, pvec))
            if abs(det) < eps:
                continue
            inv_det = 1.0 / det
            tvec = ray_o - v0
            u = float(np.dot(tvec, pvec)) * inv_det
            if u < 0.0 or u > 1.0:
                continue
            qvec = np.cross(tvec, e1)
            v = float(np.dot(ray_d, qvec)) * inv_det
            if v < 0.0 or u + v > 1.0:
                continue
            t = float(np.dot(e2, qvec)) * inv_det
            if t > eps and (best_t is None or t < best_t):
                best_t = t
        if best_t is not None:
            hits.append((fi, best_t))
    hits.sort(key=lambda h: h[1])
    return hits


def hit_test_nearest_edge(
    verts: np.ndarray,
    edges: List[Tuple[int, int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    tolerance: float = 0.35,
) -> Optional[int]:
    hits = hit_test_edges_along_ray(verts, edges, ray_o, ray_d, tolerance=tolerance)
    return hits[0][0] if hits else None


def hit_test_nearest_face(
    verts: np.ndarray,
    faces: List[List[int]],
    ray_o: np.ndarray,
    ray_d: np.ndarray,
) -> Optional[int]:
    hits = hit_test_faces_along_ray(verts, faces, ray_o, ray_d)
    return hits[0][0] if hits else None


def hit_test_gizmo_axis(
    ray_o: np.ndarray,
    ray_d: np.ndarray,
    origin: np.ndarray,
    axes: List[np.ndarray],
    mode: str = "translate",
) -> Optional[int]:
    best = None
    best_d = float("inf")
    for i, axis in enumerate(axes):
        tip = origin + axis
        mid = (origin + tip) * 0.5
        to_mid = mid - ray_o
        proj = np.dot(to_mid, ray_d)
        closest = ray_o + ray_d * proj
        d = np.linalg.norm(mid - closest)
        if d < best_d and d < 0.5:
            best_d = d
            best = i
    return best
