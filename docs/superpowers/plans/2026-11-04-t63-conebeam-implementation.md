# T-63 Implementation — Cone-Beam Forward Projection via ListmodePETProjector

**Date:** 2026-11-04
**Status:** In progress (after approvals)
**Goal:** Replace the TODO in `src/visualization/forward_project.py` (`_forward_project_parallelproj`) with a real parallelproj implementation.

## Findings (research, verified in parallelproj v2.0.2)

- **`parallelproj.ConeBeamProjector` does NOT exist** in any version (v1.3–v2.0 checked). The plan references a non-existent API.
- parallelproj provides **`ListmodePETProjector(start, end, img_shape, voxel_size, img_origin)`**, a `LinearOperator` with
  - `in_shape = (n0, n1, n2)` (voxels, parallelproj axis order)
  - `out_shape = (num_events,)` (flat)
  - `_apply` / `_adjoint` call `parallelproj_core.joseph3d_fwd/back`.
- Cone-beam is achieved by **defining each LOR as a source→detector-pixel pair** (start = source position, end = detector pixel position), computed per projection angle.
- **Reference logic** from `imtct/.../parallelproj_helper.py` (logic only, WITHOUT numba-CUDA and without imtct imports).

## Architecture Decisions Made (User Approvals)

- Structure: **subfolder** `src/backend/parallelproj/` (moved from `visualization/` to `backend/` after user approval; compute backend vs. UI).
- Internal split: `geometry.py` + `projector.py` + `layers.py` + `shape.py`.
- Reshape helpers: `shape.py` with `to_parallelproj_batch()` / `from_parallelproj_batch()`.
- Axes: parallelproj `(nx, ny, nz)` 1:1 with imtct (`pixel_size_mm`, `slice_thickness_mm`, `pixel_size_mm`).
- Position calculation: **Torch, device-parameterizable** (`dev="cpu"|"cuda"`), variable names in imtct style (`pos_beam_start/end`, `pos_source`, `pos_detector`, `R_angle`, `angle_radians`, `idx_cols`, `idx_start/idx_end`, `did`).
- Angles: **rebuilt to match the spec** — rotation about the **Z axis** (CCW from +Z), `0° = +X anterior`, `first_angle` is respected. (NOT the imtct Y-axis convention.)
- **Projection orientation (empirically verified, 0° four-region test):**
  - `col` axis = transaxial in-plane (**y**), horizontal in the image; `col 0 = left (−y)`, increasing to the right (+y).
  - `row` axis = axial (**z**), vertical in the image; row 0 = top (low z).
  - Result: `(rows, cols)` shows regions from top-left (smallest value) to bottom-right (largest value).

## File Structure

```
src/backend/parallelproj/
├── __init__.py          # Public exports (do not force heavy imports at runtime)
├── geometry.py          # ConeBeamGeometry dataclass + calculate_xray_beam_list (numpy/torch, no numba)
├── projector.py         # ConeBeamProjector(LinearOperator) — delegates to ListmodePETProjector, wraps Reshape
├── layers.py            # LinearSingleChannelOperator, AdjointLinearSingleChannelOperator, ReshapeLayer (from the docs)
└── shape.py             # Shape convention: to_parallelproj_batch / from_parallelproj_batch + docstring constant
```

## Shape Convention (core — documented in shape.py + spec)

- **World A (projection volume):** `(z, y, x)`, spacing `(dz, dy, dx)`, origin `(ox, oy, oz)`.
- **World B (parallelproj):** Voxels `(nx, ny, nz)`, spacing `(dx, dy, dz)`, origin `(ox, oy, oz)` including slice thickness in `dz`.
- **Batch input (layer):** `(B, 1, nx, ny, nz)`.
- **Projection (operator out_shape):** `(n_projs * n_rows * n_cols,)` flat (ListmodePETProjector), internal LOR order `(proj, col, row)`; `ConeBeamProjector` returns `(n_projs, n_rows, n_cols)`.
- **Result from forward_project:** batch-free `(n_projs, n_rows, n_cols)`.

## Workflow

1. Create `shape.py` — axis/batch helpers + convention constant.
2. Create `geometry.py` — `ConeBeamGeometry` + `calculate_xray_beam_list` (Torch, CPU/CUDA, Z-axis rotation per spec). ✅ DONE (verified)
3. Create `layers.py` — docs layers (LinearSingleChannelOperator, Adjoint, ReshapeLayer). ✅ DONE
4. Create `projector.py` — `ConeBeamProjector` (wraps ListmodePETProjector). ✅ DONE (joseph3d verified)
5. Create `__init__.py`. ✅ DONE
6. Extend `forward_project.py` — replace TODO, use the `PARALLELPROJ_AVAILABLE` path, wire in helpers. ⏳ TODO
7. Add tests (helper roundtrip, axis inversion, ConeBeamProjector in_shape/out_shape, forward_project non-zero with parallelproj). ⏳ Partially: `tests/unit/test_parallelproj.py` (4 tests, green)
8. Documentation: module docstring (short) + spec section 4.1 (detailed).
9. Verification: run tests in the conda env `ct-viewer` (parallelproj 2.0.2).
