from .mesh import (
    Mesh,
    create_cube,
    create_plane,
    create_sphere,
    create_cylinder,
    create_cone,
    validate_mesh_data,
    MeshValidationError,
)
from .scene import Scene, SceneObject, Transform, validate_scene_data, SceneValidationError
from .history import (
    Command,
    CommandStack,
    AddObjectCommand,
    RemoveObjectCommand,
    SetTransformCommand,
    ExtrudeMeshCommand,
    InsetMeshCommand,
)
from .sketch import (
    Sketch,
    SketchValidationError,
    validate_sketch_data,
    create_rectangle_sketch,
)
from .parameters import (
    ParameterStore,
    ParameterValidationError,
    ParameterEvaluationError,
    validate_parameter_data,
)
from .boolean import mesh_boolean, BooleanError, get_geometry_kernel_status
from .features import (
    ExtrudeFeature,
    RevolveFeature,
    HoleFeature,
    FilletFeature,
    ChamferFeature,
    ShellFeature,
    SweepFeature,
    LoftFeature,
    PatternFeature,
    FeatureHistory,
    FeatureValidationError,
    validate_extrude_data,
    validate_revolve_data,
    validate_hole_data,
    validate_fillet_data,
    validate_chamfer_data,
    validate_shell_data,
    validate_sweep_data,
    validate_loft_data,
    validate_pattern_data,
    validate_history_data,
)
from .part import Part, PartValidationError, validate_part_data
from .material import (
    MaterialStore,
    MaterialValidationError,
    validate_material_data,
    create_default_library,
)
from .cutlist import (
    CutList,
    CutListValidationError,
    generate_cut_list,
    cut_list_to_text,
    cut_list_to_grouped_text,
    cut_list_to_csv,
    group_cut_list,
    validate_cutlist_data,
)
from .bom import (
    BOM,
    BOMValidationError,
    generate_bom,
    bom_to_text,
    bom_to_csv,
    validate_bom_data,
)
from .assembly import (
    Assembly,
    Instance,
    Mate,
    AssemblyValidationError,
    validate_assembly_data,
)
from .configurations import (
    ConfigurationSet,
    ConfigurationValidationError,
    validate_configuration_data,
)
from .parametric_transform import (
    apply_translation_to_sketch,
    apply_translation_to_part_sketches,
    apply_scale_to_sketch,
    apply_scale_to_part_sketches,
    apply_rotation_to_sketch_plane,
    apply_rotation_to_part_sketch_planes,
)
from .nesting import (
    NestingJob,
    NestingValidationError,
    validate_nesting_job_data,
    nesting_job_from_cutlist,
    nesting_job_from_parts,
    DEFAULT_SHEET_SIZES,
)
from .sheet_metal import (
    SheetMetalRuleStore,
    SheetMetalRuleValidationError,
    validate_sheet_metal_rule_data,
    bend_allowance,
    bend_deduction,
    compute_flat_length,
    compute_flat_length_from_outside,
    generate_flat_pattern_polyline,
    generate_flat_pattern_with_arcs,
    generate_bend_table,
    generate_bend_table_for_rule,
    bend_table_to_csv,
    create_default_sheet_metal_rules,
)
from .joinery import (
    JoineryRules,
    JoineryValidationError,
    validate_joinery_data,
    create_default_joinery_rules,
)
from .toolpath import (
    create_stock_box,
    compute_residual_against_stock,
    extract_clearing_regions_from_mesh,
    attach_boolean_residual,
    MultiSetupProgram,
    validate_multi_setup_data,
    ToolpathJob,
    ToolpathValidationError,
    validate_toolpath_data,
    create_toolpath_from_part,
    create_rough_finish_pair,
    list_stock_mesh_candidates,
    prepare_boolean_residual_overlay,
    prepare_multi_body_residual_overlay,
)
from . import constraint_solver  # noqa: F401  # attaches Sketch.solve

# Sketch-profile CAM helpers (re-export + inject for tests that import from sketch/toolpath)
from .sketch_profile_cam import (
    extract_profile_segments,
    offset_profile_segments,
    generate_sketch_profile_gcode,
)
from . import sketch as _sketch_mod
from . import toolpath as _toolpath_mod
_sketch_mod.extract_profile_segments = extract_profile_segments
_toolpath_mod.offset_profile_segments = offset_profile_segments
_toolpath_mod.generate_sketch_profile_gcode = generate_sketch_profile_gcode

# Wire rectangular pocket strategies into ToolpathJob.generate (zigzag / concentric).
try:
    from . import pocket_strategies as _pocket_strategies
    from datetime import datetime, timezone as _timezone

    _orig_generate = _toolpath_mod.ToolpathJob.generate

    def _generate_strategy_aware(self):
        if self.rest_machining or (self.helical_entry and self.helix_radius > 0):
            return _orig_generate(self)
        lines = []
        lines.append("(PyModeler Toolpath)")
        lines.append(f"(Job: {self.name})")
        lines.append("G21" if self.unit == "mm" else "G20")
        lines.append("G90")
        lines.append(f"S{self.spindle_speed} M03")
        if self.coolant == "flood":
            lines.append("M08")
            if self.coolant_dwell > 0:
                lines.append(f"G4 P{self.coolant_dwell:.3f}")
        elif self.coolant == "mist":
            lines.append("M07")
            if self.coolant_dwell > 0:
                lines.append(f"G4 P{self.coolant_dwell:.3f}")
        lines.append(f"G00 Z{self.safe_z:.3f}")
        tool_r = self.tool_diameter / 2.0
        lines.append(f"( {self.operation} {self.strategy} )")
        start_x = self.origin_x + tool_r
        start_y = self.origin_y + tool_r
        lines.append(f"G00 X{start_x:.3f} Y{start_y:.3f}")
        lines.append(f"G01 Z{-self.depth:.3f} F{self.plunge_feed}")
        _pocket_strategies.emit_rectangular_fill(
            lines,
            origin_x=self.origin_x,
            origin_y=self.origin_y,
            width=self.width,
            height=self.height,
            tool_r=tool_r,
            feed=self.feed,
            stepover_fraction=self.stepover_fraction,
            tool_diameter=self.tool_diameter,
            strategy=self.strategy,
        )
        lines.append(f"G00 Z{self.safe_z:.3f}")
        if self.coolant != "none":
            lines.append("M09")
        lines.append("M05")
        lines.append("M30")
        self.gcode = "\n".join(lines) + "\n"
        base_len = _pocket_strategies.estimate_fill_length(
            self.width, self.height, self.depth, self.tool_diameter,
            self.stepover_fraction, self.strategy,
        )
        if self.adaptive_stepover:
            factor = 1.0 + (1.0 - self.adaptive_outer_factor) * 0.6
            self.estimated_length = base_len * factor
        else:
            self.estimated_length = base_len
        self.generated_at = datetime.now(_timezone.utc).isoformat()
        return self.gcode

    _toolpath_mod.ToolpathJob.generate = _generate_strategy_aware
except Exception:
    pass

__all__ = [
    "Mesh",
    "create_cube",
    "create_plane",
    "create_sphere",
    "create_cylinder",
    "create_cone",
    "validate_mesh_data",
    "MeshValidationError",
    "Scene",
    "SceneObject",
    "Transform",
    "validate_scene_data",
    "SceneValidationError",
    "Command",
    "CommandStack",
    "AddObjectCommand",
    "RemoveObjectCommand",
    "SetTransformCommand",
    "ExtrudeMeshCommand",
    "InsetMeshCommand",
    "Sketch",
    "SketchValidationError",
    "validate_sketch_data",
    "create_rectangle_sketch",
    "extract_profile_segments",
    "offset_profile_segments",
    "generate_sketch_profile_gcode",
    "ParameterStore",
    "ParameterValidationError",
    "ParameterEvaluationError",
    "validate_parameter_data",
    "ExtrudeFeature",
    "RevolveFeature",
    "HoleFeature",
    "FilletFeature",
    "ChamferFeature",
    "ShellFeature",
    "SweepFeature",
    "LoftFeature",
    "PatternFeature",
    "FeatureHistory",
    "FeatureValidationError",
    "validate_extrude_data",
    "validate_revolve_data",
    "validate_hole_data",
    "validate_fillet_data",
    "validate_chamfer_data",
    "validate_shell_data",
    "validate_sweep_data",
    "validate_loft_data",
    "validate_pattern_data",
    "validate_history_data",
    "Part",
    "PartValidationError",
    "validate_part_data",
    "mesh_boolean",
    "BooleanError",
    "get_geometry_kernel_status",
    "MaterialStore",
    "MaterialValidationError",
    "validate_material_data",
    "create_default_library",
    "CutList",
    "CutListValidationError",
    "generate_cut_list",
    "cut_list_to_text",
    "cut_list_to_grouped_text",
    "cut_list_to_csv",
    "group_cut_list",
    "validate_cutlist_data",
    "BOM",
    "BOMValidationError",
    "generate_bom",
    "bom_to_text",
    "bom_to_csv",
    "validate_bom_data",
    "Assembly",
    "Instance",
    "Mate",
    "AssemblyValidationError",
    "validate_assembly_data",
    "ConfigurationSet",
    "ConfigurationValidationError",
    "validate_configuration_data",
    "apply_translation_to_sketch",
    "apply_translation_to_part_sketches",
    "apply_scale_to_sketch",
    "apply_scale_to_part_sketches",
    "apply_rotation_to_sketch_plane",
    "apply_rotation_to_part_sketch_planes",
    "SheetMetalRuleStore",
    "SheetMetalRuleValidationError",
    "validate_sheet_metal_rule_data",
    "bend_allowance",
    "bend_deduction",
    "compute_flat_length",
    "compute_flat_length_from_outside",
    "generate_flat_pattern_polyline",
    "generate_flat_pattern_with_arcs",
    "generate_bend_table",
    "generate_bend_table_for_rule",
    "bend_table_to_csv",
    "create_default_sheet_metal_rules",
    "JoineryRules",
    "JoineryValidationError",
    "validate_joinery_data",
    "create_default_joinery_rules",
    "NestingJob",
    "NestingValidationError",
    "validate_nesting_job_data",
    "nesting_job_from_cutlist",
    "nesting_job_from_parts",
    "DEFAULT_SHEET_SIZES",
    "ToolpathJob",
    "ToolpathValidationError",
    "validate_toolpath_data",
    "create_toolpath_from_part",
    "create_rough_finish_pair",
    "create_stock_box",
    "compute_residual_against_stock",
    "extract_clearing_regions_from_mesh",
    "attach_boolean_residual",
    "MultiSetupProgram",
    "validate_multi_setup_data",
    "list_stock_mesh_candidates",
    "prepare_boolean_residual_overlay",
    "prepare_multi_body_residual_overlay",
]
