# Loft Guide Rails (small increment)

**Date**: 2026-12-03

## Context
Basic multi-section loft was a stub. This increment replaces it with real mesh generation and adds optional guide rails.

## Approach
- Extract polygon profiles from ordered sketches.
- Arc-length resample to a common point count (`resample_count` or auto).
- Apply integer `start_offset` to rotate subsequent profile point order (reduces twist).
- Linearly interpolate stations (controlled by `sections`).
- Optional `guide_rails`: list of polylines; the first rail’s XY is added as a lateral offset to intermediate stations.
- Side walls + end caps produce a closed mesh.
- FeatureHistory.recompute_meshes special-cases LoftFeature to pass the matching sketches.

## Schema
`guide_rails` added as optional array of point lists. Existing fields unchanged. Validation remains strict.

## Next
True guide-curve influence (scaling / orientation), multi-rail, and Sweep real mesh generation.
