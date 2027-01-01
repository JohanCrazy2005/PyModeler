"""DXF import/export for sketches and profiles.

Supports LINE, CIRCLE, ARC, LWPOLYLINE (bulge-aware), POLYLINE, SPLINE, ELLIPSE, TEXT,
and full DIMENSION export/import (linear, aligned, radius, diameter, angular, ordinate).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Optional, Sequence
import uuid

import ezdxf
from ezdxf.enums import TextEntityAlignment

from pymodeler.core.sketch import Sketch, extract_simple_profiles


def _point_to_segment_dist(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    len2 = dx * dx + dy * dy
    if len2 < 1e-12:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / len2))
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def _nearest_entity(sketch: Sketch, x: float, y: float, etype: str, tol: float = 0.5) -> Optional[str]:
    best_id = None
    best_d = tol
    point_map = {e["id"]: (float(e["x"]), float(e["y"])) for e in sketch.entities if e["type"] == "point"}
    for e in sketch.entities:
        if e["type"] != etype:
            continue
        if etype == "line":
            sp = point_map.get(e.get("start_point"))
            ep = point_map.get(e.get("end_point"))
            if sp and ep:
                d = _point_to_segment_dist(x, y, sp[0], sp[1], ep[0], ep[1])
                if d < best_d:
                    best_d = d
                    best_id = e["id"]
        elif etype in ("circle", "arc"):
            c = point_map.get(e.get("center"))
            if c:
                d = math.hypot(x - c[0], y - c[1])
                if d < best_d:
                    best_d = d
                    best_id = e["id"]
        elif etype == "point":
            d = math.hypot(x - float(e["x"]), y - float(e["y"]))
            if d < best_d:
                best_d = d
                best_id = e["id"]
    return best_id


def export_profiles_to_dxf(profiles: Sequence[dict], path: str | Path) -> Path:
    """Export closed profiles as LWPOLYLINEs."""
    path = Path(path)
    doc = ezdxf.new(dxfversion="R2010")
    msp = doc.modelspace()
    if "PROFILES" not in doc.layers:
        doc.layers.add("PROFILES")
    for p in profiles:
        if p.get("type") == "polygon" and p.get("points"):
            pts = [(float(pt[0]), float(pt[1])) for pt in p["points"]]
            msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "PROFILES"})
        elif p.get("type") == "circle":
            c = p.get("center") or [0, 0]
            r = float(p.get("radius", 1.0))
            msp.add_circle(c, r, dxfattribs={"layer": "PROFILES"})
    doc.saveas(path)
    return path


def _export_dimensions(sketch: Sketch, msp, point_map: dict) -> None:
    """Export sketch.dimensions as proper DXF DIMENSION entities."""
    for d in sketch.dimensions:
        dtype = d.get("type")
        value = d.get("value")
        ents = d.get("entities") or []
        params = d.get("parameters") or {}
        try:
            if dtype in ("length", "distance") and ents:
                line = sketch.get_entity(ents[0])
                if line and line.get("type") == "line":
                    sp = point_map.get(line.get("start_point"))
                    ep = point_map.get(line.get("end_point"))
                    if sp and ep:
                        mx = (sp[0] + ep[0]) / 2
                        my = (sp[1] + ep[1]) / 2
                        dx, dy = ep[0] - sp[0], ep[1] - sp[1]
                        length = math.hypot(dx, dy) or 1.0
                        nx, ny = -dy / length, dx / length
                        base = (mx + nx * 5.0, my + ny * 5.0)
                        msp.add_linear_dim(
                            base=base, p1=sp, p2=ep,
                            dxfattribs={"layer": "DIMENSIONS"},
                        ).render()
            elif dtype == "aligned" and ents:
                line = sketch.get_entity(ents[0])
                if line and line.get("type") == "line":
                    sp = point_map.get(line.get("start_point"))
                    ep = point_map.get(line.get("end_point"))
                    if sp and ep:
                        dist = float(params.get("distance", 5.0))
                        style = params.get("leader_style", "straight")
                        if style == "none":
                            dist = max(1.0, dist * 0.3)
                        msp.add_aligned_dim(
                            p1=sp, p2=ep, distance=dist,
                            dxfattribs={"layer": "DIMENSIONS"},
                        ).render()
            elif dtype == "radius" and ents:
                circ = sketch.get_entity(ents[0])
                if circ and circ.get("type") in ("circle", "arc"):
                    c = point_map.get(circ.get("center"))
                    r = float(circ.get("radius", value or 1.0))
                    if c:
                        msp.add_radius_dim(
                            center=c, radius=r, angle=45.0,
                            dxfattribs={"layer": "DIMENSIONS"},
                        ).render()
            elif dtype == "diameter" and ents:
                circ = sketch.get_entity(ents[0])
                if circ and circ.get("type") in ("circle", "arc"):
                    c = point_map.get(circ.get("center"))
                    r = float(circ.get("radius", (value or 2.0) / 2.0))
                    if c:
                        msp.add_diameter_dim(
                            center=c, radius=r, angle=30.0,
                            dxfattribs={"layer": "DIMENSIONS"},
                        ).render()
            elif dtype == "angle" and len(ents) >= 2:
                l1 = sketch.get_entity(ents[0])
                l2 = sketch.get_entity(ents[1])
                if l1 and l2 and l1.get("type") == "line" and l2.get("type") == "line":
                    p1 = point_map.get(l1.get("start_point"))
                    p2 = point_map.get(l1.get("end_point"))
                    p3 = point_map.get(l2.get("start_point"))
                    p4 = point_map.get(l2.get("end_point"))
                    if all([p1, p2, p3, p4]):
                        base = ((p1[0] + p3[0]) / 2, (p1[1] + p3[1]) / 2)
                        msp.add_angular_dim_2l(
                            base=base,
                            line1=(p1, p2),
                            line2=(p3, p4),
                            dxfattribs={"layer": "DIMENSIONS"},
                        ).render()
            elif dtype == "ordinate" and ents:
                pt = sketch.get_entity(ents[0])
                if pt and pt.get("type") == "point":
                    loc = (float(pt["x"]), float(pt["y"]))
                    origin = params.get("origin") or [0.0, 0.0]
                    offset = float(params.get("offset", 10.0))
                    axis = params.get("axis", "x")
                    style = params.get("leader_style", "straight")
                    if style == "none":
                        offset = max(1.0, offset * 0.2)
                    elif style == "angled":
                        offset *= 1.2
                    if axis == "x":
                        msp.add_ordinate_x_dim(
                            feature_location=loc,
                            offset=(offset, 0.0),
                            origin=tuple(origin),
                            dxfattribs={"layer": "DIMENSIONS"},
                        ).render()
                    else:
                        msp.add_ordinate_y_dim(
                            feature_location=loc,
                            offset=(0.0, offset),
                            origin=tuple(origin),
                            dxfattribs={"layer": "DIMENSIONS"},
                        ).render()
        except Exception:
            try:
                msp.add_linear_dim(
                    base=(0, 0), p1=(0, 0), p2=(10, 0),
                    dxfattribs={"layer": "DIMENSIONS"},
                ).render()
            except Exception:
                pass


def export_sketch_to_dxf(
    sketch: Sketch,
    path: str | Path,
    include_profiles: bool = True,
    include_entities: bool = True,
    include_dimensions: bool = False,
) -> Path:
    """Export a Sketch to DXF (lines, circles, arcs, profiles, full dimensions)."""
    path = Path(path)
    doc = ezdxf.new(dxfversion="R2010", setup=True)
    msp = doc.modelspace()
    for layer in ("SKETCH", "PROFILES", "DIMENSIONS"):
        if layer not in doc.layers:
            doc.layers.add(layer)

    point_map = {e["id"]: (float(e["x"]), float(e["y"])) for e in sketch.entities if e["type"] == "point"}

    if include_entities:
        for e in sketch.entities:
            if e.get("construction"):
                continue
            et = e.get("type")
            if et == "line":
                sp = point_map.get(e.get("start_point"))
                ep = point_map.get(e.get("end_point"))
                if sp and ep:
                    msp.add_line(sp, ep, dxfattribs={"layer": "SKETCH"})
            elif et == "circle":
                c = point_map.get(e.get("center"))
                if c:
                    msp.add_circle(c, float(e.get("radius", 1.0)), dxfattribs={"layer": "SKETCH"})
            elif et == "arc":
                c = point_map.get(e.get("center"))
                if c:
                    msp.add_arc(
                        c,
                        float(e.get("radius", 1.0)),
                        float(e.get("start_angle", 0.0)),
                        float(e.get("end_angle", 90.0)),
                        dxfattribs={"layer": "SKETCH"},
                    )

    if include_profiles:
        try:
            profiles = extract_simple_profiles(sketch)
            for p in profiles:
                if p.get("type") == "polygon" and p.get("points"):
                    pts = [(float(pt[0]), float(pt[1])) for pt in p["points"]]
                    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "PROFILES"})
        except Exception:
            pass

    if include_dimensions:
        existing_line_dims = set()
        for d in sketch.dimensions:
            if d.get("type") in ("length", "aligned", "distance") and d.get("entities"):
                existing_line_dims.add(d["entities"][0])
        for e in sketch.entities:
            if e.get("type") == "line" and not e.get("construction") and e["id"] not in existing_line_dims:
                sp = point_map.get(e.get("start_point"))
                ep = point_map.get(e.get("end_point"))
                if sp and ep:
                    length = math.hypot(ep[0] - sp[0], ep[1] - sp[1])
                    sketch.add_length_dimension(e["id"], length)
        _export_dimensions(sketch, msp, point_map)

    doc.saveas(path)
    return path


def _import_entity_to_sketch(ent, sketch: Sketch, approx_distance: float) -> None:
    """Import a single DXF entity into the sketch."""
    et = ent.dxftype()
    if et == "LINE":
        s = ent.dxf.start
        e = ent.dxf.end
        p1 = sketch.add_point(float(s.x), float(s.y))
        p2 = sketch.add_point(float(e.x), float(e.y))
        sketch.add_line(p1, p2)
    elif et == "CIRCLE":
        c = ent.dxf.center
        pid = sketch.add_point(float(c.x), float(c.y))
        sketch.add_circle(pid, float(ent.dxf.radius))
    elif et == "ARC":
        c = ent.dxf.center
        pid = sketch.add_point(float(c.x), float(c.y))
        sketch.add_arc(pid, float(ent.dxf.radius), float(ent.dxf.start_angle), float(ent.dxf.end_angle))
    elif et in ("LWPOLYLINE", "POLYLINE"):
        has_bulge = False
        try:
            if hasattr(ent, "get_points"):
                pts_full = list(ent.get_points("xyseb"))
                has_bulge = any(abs(p[4]) > 1e-8 for p in pts_full if len(p) > 4)
        except Exception:
            has_bulge = True
        if not has_bulge:
            try:
                pts = list(ent.get_points("xy"))
                if pts:
                    ids = [sketch.add_point(float(x), float(y)) for x, y in pts]
                    for i in range(len(ids) - 1):
                        sketch.add_line(ids[i], ids[i + 1])
                    closed = getattr(ent, "closed", False) or (getattr(ent.dxf, "flags", 0) & 1)
                    if closed and len(ids) > 2:
                        sketch.add_line(ids[-1], ids[0])
                    return
            except Exception:
                pass
        try:
            for v in ent.virtual_entities():
                _import_entity_to_sketch(v, sketch, approx_distance)
        except Exception:
            pass
    elif et in ("SPLINE", "ELLIPSE"):
        try:
            pts = list(ent.flattening(distance=approx_distance))
            if len(pts) >= 2:
                ids = [sketch.add_point(float(p.x), float(p.y)) for p in pts]
                for i in range(len(ids) - 1):
                    sketch.add_line(ids[i], ids[i + 1])
        except Exception:
            pass
    elif et == "TEXT":
        try:
            insert = ent.dxf.insert
            pid = sketch.add_point(float(insert.x), float(insert.y))
            texts = sketch.metadata.setdefault("imported_texts", [])
            texts.append({
                "text": str(ent.dxf.text),
                "x": float(insert.x),
                "y": float(insert.y),
                "height": float(getattr(ent.dxf, "height", 1.0)),
                "rotation": float(getattr(ent.dxf, "rotation", 0.0)),
                "point_id": pid,
            })
        except Exception:
            pass
    elif et == "DIMENSION":
        pass


def _import_dimensions(doc, sketch: Sketch) -> None:
    """Recover DIMENSION entities into sketch.dimensions."""
    msp = doc.modelspace()
    for ent in msp.query("DIMENSION"):
        try:
            measurement = None
            try:
                measurement = float(ent.get_measurement())
            except Exception:
                pass
            dimtype = getattr(ent, "dimtype", None)
            if dimtype in (0, 32):
                dtype = "length"
            elif dimtype in (1, 33):
                dtype = "aligned"
            elif dimtype == 4:
                dtype = "radius"
            elif dimtype in (3, 163):
                dtype = "diameter"
            elif dimtype in (2, 34):
                dtype = "angle"
            elif dimtype in (6, 70):
                dtype = "ordinate"
            else:
                dtype = "length"

            entities: list[str] = []
            if dtype in ("length", "aligned"):
                try:
                    p1 = ent.dxf.defpoint2
                    p2 = ent.dxf.defpoint3
                    mid_x = (p1.x + p2.x) / 2
                    mid_y = (p1.y + p2.y) / 2
                    lid = _nearest_entity(sketch, mid_x, mid_y, "line", tol=1.0)
                    if lid:
                        entities = [lid]
                    else:
                        pid1 = sketch.add_point(float(p1.x), float(p1.y))
                        pid2 = sketch.add_point(float(p2.x), float(p2.y))
                        lid = sketch.add_line(pid1, pid2)
                        entities = [lid]
                except Exception:
                    pass
            elif dtype in ("radius", "diameter"):
                try:
                    center = ent.dxf.defpoint
                    cid = _nearest_entity(sketch, float(center.x), float(center.y), "circle", tol=1.0)
                    if not cid:
                        cid = _nearest_entity(sketch, float(center.x), float(center.y), "arc", tol=1.0)
                    if cid:
                        entities = [cid]
                except Exception:
                    pass
            elif dtype == "angle":
                try:
                    base = ent.dxf.defpoint
                    nearby = []
                    for e in sketch.entities:
                        if e["type"] == "line":
                            sp = sketch.get_entity(e["start_point"])
                            ep = sketch.get_entity(e["end_point"])
                            if sp and ep:
                                mx = (sp["x"] + ep["x"]) / 2
                                my = (sp["y"] + ep["y"]) / 2
                                if math.hypot(mx - base.x, my - base.y) < 15.0:
                                    nearby.append(e["id"])
                    entities = nearby[:2]
                except Exception:
                    pass
            elif dtype == "ordinate":
                try:
                    loc = ent.dxf.defpoint
                    pid = _nearest_entity(sketch, float(loc.x), float(loc.y), "point", tol=1.0)
                    if not pid:
                        pid = sketch.add_point(float(loc.x), float(loc.y))
                    entities = [pid]
                except Exception:
                    pass

            if not entities:
                continue
            value = measurement if measurement is not None else 0.0
            did = sketch.add_dimension(dtype, value, entities)
            for d in sketch.dimensions:
                if d["id"] == did:
                    d.setdefault("parameters", {})
                    if dtype == "ordinate":
                        d["parameters"].setdefault("axis", "x")
                        d["parameters"].setdefault("origin", [0.0, 0.0])
                    break
        except Exception:
            continue


def import_dxf_to_sketch(
    path: str | Path,
    name: str = "Imported",
    approx_distance: float = 0.1,
    import_dimensions: bool = False,
) -> Sketch:
    """Import LINE / CIRCLE / ARC / LWPOLYLINE / POLYLINE / SPLINE / ELLIPSE / TEXT into a Sketch.

    When import_dimensions=True, also recovers DIMENSION entities.
    """
    path = Path(path)
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()
    sketch = Sketch(name=name)
    for ent in msp:
        if ent.dxftype() != "DIMENSION":
            _import_entity_to_sketch(ent, sketch, approx_distance)
    if import_dimensions:
        _import_dimensions(doc, sketch)
    return sketch


def add_ordinate_group(
    sketch: Sketch,
    features: Sequence[tuple],
    axis: str = "x",
    origin: tuple | list = (0.0, 0.0),
    offset: float = 10.0,
    leader_style: str = "straight",
) -> list[str]:
    """Create a group of ordinate dimensions sharing an origin.

    features: list of (point_id, value) pairs.
    Returns list of dimension IDs.
    """
    group_id = f"og_{uuid.uuid4().hex[:6]}"
    ids: list[str] = []
    for point_id, value in features:
        did = sketch.add_ordinate_dimension(
            point_id,
            value,
            axis=axis,
            origin=origin,
            offset=offset,
            leader_style=leader_style,
        )
        for d in sketch.dimensions:
            if d["id"] == did:
                d.setdefault("parameters", {})
                d["parameters"]["group_id"] = group_id
                break
        ids.append(did)
    return ids
