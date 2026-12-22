"""Basic mesh Boolean helpers (Join / Cut / Intersect).

Uses trimesh + optional manifold3d when available (robust, cross-platform).
Falls back to simple concatenation for Join; raises a clear error for Cut/Intersect
if no Boolean engine is present or operation fails after retries.

Improvements:
- Multi-pass lightweight repair (merge, unique faces, non-degenerate, winding, normals, hole fill).
- Volume sanity checks on result when possible.
- Fallback strategies: retry with process=True, different engines, or approximate for join.
- Non-manifold recovery: post-Boolean repair + attempt to split into clean components.
- Multi-body support: optional split of disconnected results into separate meshes.
"""

from __future__ import annotations

from typing import Literal, Optional, List

from .mesh import Mesh

BooleanOp = Literal["join", "cut", "intersect"]


class BooleanError(RuntimeError):
    """Raised when a Boolean operation cannot be performed."""


def repair_mesh(mesh: Mesh, merge_tol: float = 1e-6) -> Mesh:
    """Attempt a lightweight multi-pass repair of a Mesh using trimesh.

    Merges near-coincident vertices, drops degenerate/duplicate faces,
    fixes winding and normals, and fills simple holes. Multiple passes
    for better robustness on messy inputs. Returns a new Mesh.
    Falls back to the original mesh if repair fails or trimesh is unavailable.
    """
    try:
        import trimesh
        import numpy as np
    except ImportError:
        return mesh

    try:
        tm = _to_trimesh(mesh)
        # Multi-pass cleanup
        for _ in range(3):  # one extra pass for edge cases
            tm.merge_vertices(digits_vertex=None, digits_norm=None, merge_tex=False, merge_norm=False)
            tm.update_faces(tm.unique_faces())
            tm.update_faces(tm.nondegenerate_faces())
            tm.remove_unreferenced_vertices()
            try:
                trimesh.repair.fix_winding(tm)
                trimesh.repair.fix_normals(tm)
            except Exception:
                pass
            if not tm.is_watertight:
                try:
                    trimesh.repair.fill_holes(tm)
                except Exception:
                    pass
            tm.remove_unreferenced_vertices()
        return _from_trimesh(tm, name=mesh.name)
    except Exception:
        return mesh


def _to_trimesh(mesh: Mesh, process: bool = False):
    """Convert our Mesh to a trimesh.Trimesh (triangulated)."""
    try:
        import trimesh
        import numpy as np
    except ImportError as e:
        raise BooleanError("trimesh is required for mesh Booleans") from e

    verts = np.asarray(mesh.vertices, dtype=float)
    faces = mesh.faces
    # Ensure all faces are triangles for the Boolean engine
    tris = []
    for f in faces:
        if len(f) == 3:
            tris.append(f)
        elif len(f) == 4:
            # Fan or simple split
            tris.append([f[0], f[1], f[2]])
            tris.append([f[0], f[2], f[3]])
        else:
            # Fan from first vertex
            for i in range(1, len(f) - 1):
                tris.append([f[0], f[i], f[i + 1]])
    if not tris:
        raise BooleanError("Mesh has no faces")
    return trimesh.Trimesh(vertices=verts, faces=np.asarray(tris, dtype=int), process=process)


def _from_trimesh(tm, name: str = "Boolean") -> Mesh:
    """Convert a trimesh result back to our Mesh."""
    verts = tm.vertices.tolist()
    faces = tm.faces.tolist()
    return Mesh(vertices=verts, faces=faces, name=name)


def _approx_volume(mesh: Mesh) -> float:
    """Approximate absolute volume using trimesh if available, else 0."""
    try:
        import trimesh
        tm = _to_trimesh(mesh)
        if tm.is_watertight:
            return abs(float(tm.volume))
        return abs(float(tm.convex_hull.volume)) if len(tm.vertices) >= 4 else 0.0
    except Exception:
        return 0.0


def split_into_bodies(mesh: Mesh, name_prefix: str = "Body") -> List[Mesh]:
    """Split a mesh into connected components (multi-body).

    Returns a list of Mesh objects, one per connected component.
    Falls back to a single-item list containing the original if split fails
    or trimesh is unavailable.
    """
    try:
        import trimesh
        tm = _to_trimesh(mesh, process=False)
        # split into connected components
        components = tm.split(only_watertight=False)
        if not components:
            return [mesh]
        result = []
        for i, comp in enumerate(components):
            if len(comp.faces) == 0:
                continue
            result.append(_from_trimesh(comp, name=f"{name_prefix}_{i}"))
        return result if result else [mesh]
    except Exception:
        return [mesh]


def mesh_boolean(
    target: Mesh,
    tool: Mesh,
    operation: BooleanOp,
    name: Optional[str] = None,
    return_multi: bool = False,
) -> Mesh | List[Mesh]:
    """Apply a Boolean operation between two meshes with robustness improvements.

    Parameters
    ----------
    target, tool : Mesh
        Solid (preferably watertight) meshes.
    operation : "join" | "cut" | "intersect"
    name : optional result name
    return_multi : if True, return list of bodies (split connected components);
                   otherwise return a single combined Mesh (default).

    Returns
    -------
    Mesh or List[Mesh]
        Result of the operation. If return_multi=True, a list of components.
    """
    op = operation.lower()
    if op not in ("join", "cut", "intersect"):
        raise BooleanError(f"Unknown Boolean operation: {operation}")

    result_name = name or f"{target.name}_{op}"

    # Always repair inputs for better success
    target_r = repair_mesh(target)
    tool_r = repair_mesh(tool)

    try:
        import trimesh
        # Prefer trueform (if installed and packaging stable), then manifold3d, then trimesh default
        engines_to_try = []
        try:
            import trueform  # noqa: F401
            engines_to_try.append("trueform")
        except ImportError:
            pass
        try:
            import manifold3d  # noqa: F401
            engines_to_try.append("manifold")
        except ImportError:
            pass
        engines_to_try.append(None)  # trimesh default / fallback

        last_exc = None
        for engine in engines_to_try:
            try:
                a = _to_trimesh(target_r, process=False)
                b = _to_trimesh(tool_r, process=False)

                kwargs = {}
                if engine is not None:
                    kwargs["engine"] = engine
                # Disable strict volume check in trimesh; we do our own
                kwargs["check_volume"] = False

                if op == "join":
                    result = trimesh.boolean.union([a, b], **kwargs)
                elif op == "cut":
                    result = trimesh.boolean.difference([a, b], **kwargs)
                else:  # intersect
                    result = trimesh.boolean.intersection([a, b], **kwargs)

                if result is None or len(result.faces) == 0:
                    # Empty is acceptable for intersect with no overlap
                    if op == "intersect":
                        empty = Mesh(vertices=[], faces=[], name=result_name)
                        return [empty] if return_multi else empty
                    raise BooleanError(f"Boolean {op} produced empty result")

                # Post-repair the result for non-manifold recovery
                repaired = repair_mesh(_from_trimesh(result, name=result_name))

                # Volume sanity check
                vol = _approx_volume(repaired)
                if vol < 1e-9 and op != "intersect":
                    raise BooleanError(f"Boolean {op} produced near-zero volume")

                if return_multi:
                    return split_into_bodies(repaired, name_prefix=result_name)
                return repaired
            except Exception as exc:
                last_exc = exc
                continue

        # If all engines failed, try once more with process=True on inputs
        try:
            a = _to_trimesh(target_r, process=True)
            b = _to_trimesh(tool_r, process=True)
            if op == "join":
                result = trimesh.boolean.union([a, b], check_volume=False)
            elif op == "cut":
                result = trimesh.boolean.difference([a, b], check_volume=False)
            else:
                result = trimesh.boolean.intersection([a, b], check_volume=False)
            if result is not None and len(result.faces) > 0:
                repaired = repair_mesh(_from_trimesh(result, name=result_name))
                if return_multi:
                    return split_into_bodies(repaired, name_prefix=result_name)
                return repaired
        except Exception as exc:
            last_exc = exc

        raise BooleanError(f"Boolean {op} failed after retries: {last_exc}")

    except Exception as exc:
        # Fallback only for join: simple concatenation
        if op == "join":
            concat = _concatenate(target, tool, name=result_name)
            if return_multi:
                return split_into_bodies(concat, name_prefix=result_name)
            return concat
        raise BooleanError(
            f"Boolean {op} failed (engine may be missing or meshes non-manifold): {exc}"
        ) from exc


def _concatenate(a: Mesh, b: Mesh, name: str) -> Mesh:
    """Simple vertex/face concatenation (union approximation when no real Boolean engine)."""
    offset = len(a.vertices)
    verts = [list(v) for v in a.vertices] + [list(v) for v in b.vertices]
    faces = [list(f) for f in a.faces] + [[i + offset for i in f] for f in b.faces]
    return Mesh(vertices=verts, faces=faces, name=name)


def preferred_boolean_engine() -> str | None:
    """Return the preferred Boolean engine name for trimesh, or None for default.

    Preference order (when installed): trueform → manifold → trimesh default.
    Mirrors the engine trial order in mesh_boolean.
    """
    try:
        import trueform  # noqa: F401
        return "trueform"
    except ImportError:
        pass
    try:
        import manifold3d  # noqa: F401
        return "manifold"
    except ImportError:
        pass
    try:
        import trimesh  # noqa: F401
        return None  # trimesh default engine
    except ImportError:
        return None


def get_geometry_kernel_status() -> dict:
    """Report available geometry / Boolean backends.

    Returns a dict suitable for UI status, logging, or diagnostics.
    Pure-Python mesh core is always present; robust engines are optional.
    Preference order: trueform (when installed) → manifold3d → trimesh default.
    """
    status = {
        "core": "mesh",
        "trimesh": False,
        "manifold3d": False,
        "trueform": False,
        "cadquery": False,
        "preferred_engine": None,
        "engine_preference_order": ["trueform", "manifold", "trimesh-default"],
        "recommended_action": "pip install manifold3d  # robust mesh Booleans; optional: trueform",
        "notes": (
            "Pure-Python mesh + optional trueform/manifold3d is the current strategy. "
            "trueform is preferred when installed; manifold3d is the recommended public fallback. "
            "Full B-Rep (CadQuery/build123d) is optional later if analytic fidelity is required."
        ),
    }
    try:
        import trimesh  # noqa: F401
        status["trimesh"] = True
    except ImportError:
        pass
    try:
        import manifold3d  # noqa: F401
        status["manifold3d"] = True
    except ImportError:
        pass
    try:
        import trueform  # noqa: F401
        status["trueform"] = True
    except ImportError:
        pass
    try:
        import cadquery  # noqa: F401
        status["cadquery"] = True
        status["notes"] += " CadQuery is available for optional B-Rep sheet-metal unfold bridge."
    except ImportError:
        pass

    # Preferred engine reporting (matches mesh_boolean trial order)
    if status["trueform"]:
        status["preferred_engine"] = "trueform"
        status["recommended_action"] = "trueform available – preferred Boolean engine active"
    elif status["manifold3d"]:
        status["preferred_engine"] = "manifold"
        status["recommended_action"] = "manifold3d available – robust Booleans active"
    elif status["trimesh"]:
        status["preferred_engine"] = "trimesh-default"
        status["recommended_action"] = (
            "pip install manifold3d  # recommended robust Booleans; optional trueform"
        )
    else:
        status["preferred_engine"] = None
        status["recommended_action"] = "pip install trimesh manifold3d  # mesh + Booleans"
    return status
