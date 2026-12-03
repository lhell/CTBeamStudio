
# CTBeamStudio — Implementation Plan

**Project:** `Res_Indep_CTO` / `src/visualization/`
**As of:** 2026-12-01
**Start:** Wed, 2026-10-14

## Guiding Principles

| Principle | Consequence |
|---|---|
| No data in the repo or image | phantom + synthetic fixtures only |
| `pydicom` only | no SimpleITK, no ITK |
| Viewer without Torch | separate dependency groups |
| HU internally | normalization only in the display |

## Phases, Topics, and Number Ranges

Numbers are assigned by the project **permanently** — they appear in code comments,
tests, CI workflows, specs, and commit messages (nearly 800 occurrences). Old numbers
therefore say nothing about their topic; the topic provides the **phase**, and that
is where the entry belongs.

**New numbering from the next entry:** `T-<Phase>-<NN>`, where `<Phase>` is the
number from the table below and `<NN>` is a two-digit sequence number **per phase**,
starting at `01`. The next new task in Phase 11 is therefore `T-11-01`, the next in
Phase 12 `T-12-01`. All existing numbers `T-01` through `T-110` remain unchanged —
the mixed notation in the table is intentional. Unstructured new numbers from
`T-111` onward are no longer issued.

| Phase | Topic | Numbers |
|---|---|---|
| 0 | License & hygiene | T-01 – T-04 |
| 1 | Core & backend (`Volume`, loaders, MPR, restructuring) | T-10 – T-14, T-78, T-01-01 |
| 2 | App (viewer, sidebar, panels) | T-20 – T-23 |
| 3 | Tests & tooling | T-30 – T-33, T-81, T-91 |
| 4 | Deploy (Dockerfile, CI) | T-40 – T-44 |
| 5 | Projection Geometry | T-50 – T-53 |
| 6 | Projection geometry in 3D | T-54 – T-56a |
| 7 | Docker Self-Deployment | T-71 – T-74 |
| 8 | Forward Projection & Attenuation | T-61 – T-63, T-79, T-80, T-108, T-08-01, T-08-02 |
| 9 | Sinogram & measurement data | T-64 – T-66, T-90, T-92, T-93, T-98, T-102 |
| 10 | Comparison simulated vs. measured | T-67 – T-69 |
| 11 | App & Viewer (integration, layout, 3D) | T-70, T-82 – T-89, T-94 – T-97, T-99 – T-101, T-103, T-109, T-110, T-11-01 – T-11-15 |
| 12 | Release Readiness | T-104 – T-107, T-12-01 |
| 13 | Documentation (public docs & CI consistency) | T-13-01 – T-13-08 |
| – | Research backlog | T-75 – T-77 |

**New task:** `T-<Phase>-<NN>` per the rule above, with the entry under the phase of
its topic — not at the end of the file. If a task is found filed under the wrong
topic, the entry moves, never the number.

## Phase 0 — License & hygiene (days 1–2)

### `[x]` T-01 — License files
- **Goal:** Project can be published legally.
- **Files:** `LICENSE` (MIT), `NOTICE`, `../SECURITY.md`
- **Depends on:** –
- **Acceptance:** All three files at the root; `NOTICE` names the third-party licenses of `pydicom`, `numpy`, `streamlit`, `pylibjpeg`.

### `[x]` T-02 — Check Git history
- **Goal:** No patient data or secrets in the history.
- **Files:** –
- **Depends on:** –
- **Acceptance:** `git log --all --diff-filter=A --name-only` contains no `.dcm`, `.ima`, `.npy`, `.ckpt`, `.env`. If found: history rewrite **before** the first push.

### `[x]` T-03 — Data guards
- **Goal:** Data cannot be published accidentally.
- **Files:** `../.gitignore`, `.dockerignore`, `Dockerfile`, `.github/workflows/ci.yml`
- **Depends on:** T-02
- **Acceptance:** CI job fails when a test file `test.dcm` is tracked (verify once locally, then revert).

### `[x]` T-04 — Data documentation
- **Goal:** Access and citation requirements documented.
- **Files:** `docs/data.md`, `CITATION.cff`, `configs/datasets/aapm_ldct2016.yaml`
- **Depends on:** –
- **Acceptance:** `docs/data.md` describes the registration process for the AAPM Challenge 2016, contains the verbatim required citations and the sentence that the repo does not distribute data.

## Phase 1 — Core & backend (days 2–4)

### `[x]` T-10 — `Volume` dataclass
- **Goal:** Common exchange format for all loaders.
- **Files:** `src/visualization/volume.py`
- **Depends on:** –
- **Acceptance:** Fields `array` (`np.int16`/`float32`, HU, axes `(z, y, x)`), `spacing` (mm, `(z, y, x)`), `origin`, `meta: dict`. `__post_init__` validates shape and spacing length and raises `ValueError` for spacing ≤ 0.

### `[x]` T-11 — DICOM loader
- **Goal:** DICOM series → `Volume` in HU.
- **Files:** `src/visualization/loaders/dicom.py`
- **Depends on:** T-10
- **Acceptance:**
  - `scan_series(root)` groups by `SeriesInstanceUID`, returns patient, `SeriesDescription`, slice count, dose class.
  - Sorting via projection of `ImagePositionPatient` onto the slice normal from `ImageOrientationPatient`.
  - HU via `RescaleSlope`/`RescaleIntercept`.
  - Inconsistent slice spacing (> 1 % deviation) → `ValueError` with position information.
  - Gantry tilt (`ImageOrientationPatient` not axis-aligned) → warning, no abort; noted in the docstring as a v1 limitation.

### `[x]` T-12 — NPY loader
- **Goal:** Load existing AAPM `.npy` files.
- **Files:** `src/visualization/loaders/npy.py`
- **Depends on:** T-10
- **Decision:** `preprocess_aapm.py` writes **raw HU** → no rescaling, only a plausibility check.
- **Acceptance:**
  - `load_npy(path)` loads a single .npy file (2D or 3D)
  - `scan_npy_folder(root)` finds .npy files, sorts numerically
  - `load_npy_series(files)` stacks several 2D/3D files
  - Auto-detection of HU vs 1/mm based on dtype and value range
  - Optional `unit` and `spacing` parameters

### `[x]` T-13 — Windowing
- **Goal:** HU → 8-bit grayscale values.
- **Files:** `src/visualization/windowing.py`
- **Depends on:** T-10
- **Acceptance:** `apply_window(array, center, width)` returns `uint8`; presets `lung (-600/1500)`, `abdomen (40/400)`, `bone (400/1800)`, `brain (40/80)`; `width <= 0` → `ValueError`; clipping without overflow for `int16` input.

### `[x]` T-14 — Reslicing / MPR
- **Goal:** Axial, coronal, sagittal with anisotropic spacing.
- **Files:** `src/visualization/mpr.py`
- **Depends on:** T-10
- **Acceptance:** `extract_slice(volume, plane, index)` returns image **and** in-plane spacing; aspect ratio is computed from spacing, not pixel count. Test case: volume with spacing `(3.0, 0.7, 0.7)` yields an aspect ratio of ≈ 4.29 in the coronal slice.
- **Status:** ✅ Done (Oct 19, 2026)
- **Implementation:**
  - 3-column MPR layout (axial, coronal, sagittal)
  - Slice sliders + jump buttons (⏮/⏭)
  - Isotropic resampling for correct aspect ratio
  - Hover coordinates via JavaScript
  - Click-to-focus + keyboard navigation (arrows, Home/End, Tab)

### `[x]` T-78 — Backend restructuring (refactor)
- **Goal:** Separate the numeric/data backend from the UI (one-way dependency: `visualization` → `backend`).
- **Files:** `src/backend/{volume,geometry,forward_project}.py`, `src/backend/loaders/`, packaging `pyproject.toml`
- **Depends on:** T-63
- **Acceptance:** `Volume`, `ProjectionGeometry`, `forward_project`, and loaders (dicom, npy, projection) live under `src/backend/`; `import backend` works without parallelproj (lazy); all imports (UI, tests, scripts) updated; test suite green.
- **Status:** ✅ Done (Nov 4, 2026) — see spec `docs/superpowers/specs/2026-11-04-backend-restructure-design.md`.

### `[x]` T-01-01 — Convert DICOM origin to the FP world coordinate system
- **Goal:** The DICOM loader reorients the grid into the project frame (x = anterior, y = left) but returned the origin as raw DICOM LPS. For off-center or rectangular volumes the FP therefore ends up mirrored/offset. Audit finding #6.
- **Files:** `src/backend/loaders/dicom.py`, `src/backend/volume.py`, `src/backend/forward_project.py`, `src/visualization/volume3d.py` (docs/comments), `docs/geometry.md`, `tests/unit/test_dicom_loader.py` (1 new test + origin assertion), `docs/audit-2026-11-13-findings.md`
- **Depends on:** T-11, T-94
- **Implementation:** For `standard_axial`: `origin = (-(y_LPS + (nrows - 1) * row_spacing), x_LPS, z_first)` — the same transformation as for the flipped/transposed grid. Non-axial data retain the raw origin (gantry tilt remains a warning).
- **Acceptance:** Origin of the first voxel is in the project frame, FP and 3D view use the same position; the centered square case remains unchanged; full suite green, 0 skips.
- **Status:** ✅ Done (Nov 19, 2026) — 1 new test for off-center/rectangular (IPP (20.0, −30.0, 5.0), 4×6, spacing (0.5, 0.8) → origin (28.5, 20.0, 5.0)); reorientation test pins the centered case (−1.5, 0.0, 0.0). `Volume.origin` documented as project frame in the dataclass, FP, 3D view, and `docs/geometry.md`; audit #6 set to `fixed`. Suite green, 0 skips (Git Bash on PATH); flake8/black/isort clean.

## Phase 2 — App (days 4–5)

### `[x]` T-20 — Streamlit app
- **Files:** `src/visualization/app.py`, `configs/viewer.yaml`
- **Depends on:** T-11, T-13, T-14
- **Acceptance:** Layer selection, slice slider, window presets + manual center/width input; HU value under the cursor or at least min/max of the current slice visible.
- **Status:** ✅ Done (Oct 19, 2026)
- **Implementation:**
  - MPR views with sliders
  - Window presets (lung, abdomen, bone, brain) + manual controls
  - Hover coordinates (x,y tooltip on images)
  - Click-to-focus for keyboard navigation
  - Jump buttons (⏮/⏭) for first/last slice
  - Session state persistence

### `[x]` T-21 — Series selection
- **Files:** `src/visualization/app.py`
- **Depends on:** T-11, T-20
- **Acceptance:** Sidebar lists found series with patient, description, slice count (no dose class, no localizer flag).
- **Status:** ✅ Done (Oct 23, 2026)
- **Implementation:** Format "{patient_id} - {series_description} - {n_slices} slices"

### [x] T-22 — Demo phantom
- **Files:** `src/visualization/phantom.py`, `src/visualization/sidebar.py`, `src/visualization/app.py`
- **Depends on:** T-10
- **Acceptance:** Starting without a DICOM folder loads a synthetic phantom with plausible HU (air −1000, water 0, bone inclusions ~+800) with anisotropic spacing; a banner indicates demo mode.
- **Status:** ✅ Done (Oct 27, 2026)
- **Implementation:**
  - Added `create_shepp_logan_hu()` and `create_demo_volume()` to phantom.py
  - Returns Volume with HU values (-1000 to +800) and anisotropic spacing (3.0, 0.7, 0.7) mm
  - Auto-loads in sidebar.py when no DICOM folder and no cached volume
  - Demo banner shown in app.py when demo_mode is active
- **Update (Nov 6, 2026):** `create_shepp_logan_3d()` now builds a true 3D
  phantom from ellipsoids instead of stacking the 2D slice. Ellipsoid geometry
  follows Kak & Slaney (1 phantom unit = 100 mm), painted outside-in with
  anatomical HU values: air −1000, skull +1000, brain 40, white matter 30,
  ventricles 10, lesions 60. Defaults are `size=256, num_slices=64,
  spacing=(3.0, 0.75, 0.75)` → 192 × 192 × 192 mm FOV. The returned array is
  `int16` HU; `create_shepp_logan_hu()`/`create_demo_volume()` wrap it in a
  `Volume`. Tests now assert differing axial slices and a real coronal/sagittal
  head profile instead of identical extruded slices.

### `[x]` T-23 — 3D visualization with source/detector
- **Goal:** Display the volume in 3D with X-ray source and detector in the DICOM coordinate system.
- **Files:** `src/visualization/volume3d.py`
- **Depends on:** T-10, T-11
- **Acceptance:**
  - 3D volume visualization (Plotly)
  - X-ray source (isocenter) and detector wings positioned according to the DICOM Patient Coordinate System
  - Rotation/zoom of the 3D view
  - Optional: beam path drawn
- **Status:** ✅ Done (Oct 24, 2026)

#### T-23 detailed plan

| Subtask | Description | Dependency | Status |
|---------|--------------|--------------|--------|
| T-23.1 | Library selection: PyVista vs Plotly | — | ✅ Done (Plotly, VTK compatibility issues on Windows) |
| T-23.2 | Create `Volume3D` dataclass | T-10 | ✅ Done |
| T-23.3 | 3D volume rendering (iso-surface or volume render, selectable) | T-23.1 | ✅ Done |
| T-23.4 | DICOM coordinate system transformation | T-11 | ✅ Done |
| T-23.5 | Visualize X-ray source & detector | T-23.4 | ✅ Done |
| T-23.6 | Interaction: rotation/zoom | T-23.3 | ✅ Done |
| T-23.7 | Integration into Streamlit app | T-20 | ✅ Done |
| T-23.8 | Tests for volume3d.py | T-30 | ✅ Done (Nov 13, 2026) — covered by T-94 (`tests/unit/test_volume3d.py`, 5 tests: origin placement, downsample shift, detector convention, legacy path) |

#### Technical decisions

| Decision | Options | Favorite |
|----------|---------|----------|
| 3D library | PyVista, Plotly | **Plotly** (no VTK compatibility issues on Windows) |
| Volume display | Dropdown menu: "Iso-Surface" (default), "Volume Rendering" | Both selectable, **default: iso-surface** |
| Coordinate system | Patient, Slice, Scanner | Patient (DICOM standard) |
| Detector positioning | Fixed SID, computed from gantry | Fixed SID (1000mm default) |
| Volume positioning | Isocenter at the origin (0,0,0) | Volume centered at the origin |

## Phase 3 — Tests & tooling (days 5–6)

### `[x]` T-30 — Synthetic fixtures
- **Files:** `tests/conftest.py`
- **Depends on:** T-10
- **Acceptance:** Fixture creates a series in `tmp_path` via `pydicom` with correct `ImagePositionPatient`, `RescaleSlope/Intercept`, `SeriesDescription`; no binary data in the repo.
- **Status:** ✅ Done (Oct 23, 2026)
- **Implementation:** `create_ct_dicom()` fixture creates synthetic CT DICOM files with all required tags

### `[x]` T-31 — Loader tests
- **Files:** `tests/unit/test_dicom_loader.py`, `tests/unit/test_npy_loader.py`
- **Depends on:** T-11, T-12, T-30
- **Acceptance:**
  - DICOM: sort order, HU conversion, spacing mismatch → `ValueError`, `classify_dose`
  - NPY: 2D/3D support, folder scan, series loading, unit detection

### `[x]` T-32 — Windowing & MPR tests
- **Files:** `tests/visualization/test_windowing.py`, `tests/visualization/test_mpr.py`
- **Depends on:** T-13, T-14
- **Acceptance:** Window boundaries exact (0 and 255 at the edges), aspect ratio case from T-14, `width=0` → `ValueError`.
- **Status:** ✅ Done (Oct 19, 2026)

### `[x]` T-33 — Data validation script
- **Files:** `scripts/check_aapm.py`
- **Depends on:** T-11
- **Acceptance:** Tabular output of series; exit 2 for missing directory or zero series; warning when all series are `unknown`.
- **Status:** ✅ Done (Oct 23, 2026)
- **Implementation:** Scans directory, shows table with patient ID, series description, slices, dose class

### `[x]` T-81 — Fast UI smoke test (replaces T-70d)
- **Goal:** Re-cover tab/sidebar layout without slowing down the test suite.
- **Background:** The six `AppTest` tests from T-70d took **96.8 s** (~75 % of the suite) because each test starts a complete Streamlit script run. One `AppTest.run()` costs 10–30 s: ~8 s importing `visualization.volume3d` (skimage/pyvista) and ~3.6 s in `load_last_loaded()` (87 KB cache with 560 dead network paths). Removed in `8de260b`, the file remains in history (`6307a6a`).
- **Files:** `tests/integration/test_ui_smoke.py` (new)
- **Depends on:** T-70
- **Implementation:**
  1. **One** `AppTest` instance per module (`scope="module"`), not per test.
  2. Set session state in advance (`demo_mode`, `volume`) so `load_initial_volume()` and the cache path are skipped.
  3. Force `auto_load_cache=False` to avoid touching the 560 dead `O:` paths.
  4. Measure the `visualization.volume3d` import; load the 3D renderer lazily if needed.
  5. Optional `@pytest.mark.slow`, excluded by default (`-m "not slow"`).
- **Acceptance:** Tab order, sidebar controls, geometry hint, and measurement load covered; runtime < 15 s; suite stays under 20 s.
- **Status:** ✅ Done (Nov 9, 2026) — `tests/integration/test_ui_smoke.py` covers tab order, sidebar controls (section order, expanded defaults, no "Data" header, cache controls at the top), geometry hint, missing-inputs hint, measurement load, and empty-state startup (14 tests, one module-wide `AppTest` instance). **Runtime target met:** module ~5 s, suite ~16–20 s (previously 22 s / 30 s). The former bottleneck `pyvista` (~5.6 s) has disappeared from the startup path entirely thanks to the lazy import (`test_volume3d_import.py`) and shelving the PyVista render mode (T-82/T-84).

### `[x]` T-91 — Conda env `ct-viewer` mandatory, no skipped tests

- **Goal:** Project commands run exclusively in conda env `ct-viewer`; the suite no longer reports skips.
- **Background:** `pytest` with system Python (3.13) skipped the four parallelproj tests because `parallelproj_c.dll` is on `PATH` only in the activated env — so the tests *never ran* even though they exist in the repo. In addition, `LINTING.md` claimed `flake8`/`black`/`isort` were **not** installed in the env and had to run from system Python; in fact they are available in the env via the `dev` extra.
- **Implementation:**
  1. New: `AGENTS.md` (auto-loaded) with a mandatory env rule, exact activation commands, lint order, hard rules, and test bar.
  2. `LINTING.md`: corrected the incorrect tool availability (all three in the env, one interpreter for lint and tests).
  3. `pyproject.toml`: add `nibabel` to `dev` — the suite covers NIfTI loading; without nibabel these four tests skip silently. `.[dev]` is therefore sufficient for a full run; `nifti` remains the pure runtime extra.
  4. `environment.yml` and `.github/workflows/ci.yml`: kept at `.[dev]` (now covers nibabel).
  5. `INSTALLATION.md`: removed the documented `.[cpu]`/`.[gpu]` commands — these extras **never** existed in `pyproject.toml` (checked via `git log -S`), and `pip` accepts `.[anything]` without any warning but installs nothing; replaced with the actual conda commands. Also corrected `parallelproj.__version__` (does not exist) and `parallelproj_core` (module does not exist) to `parallelproj.cuda_present`.
  6. `docs/local-environment.md`, `docs/README.md`, `AGENTS.md`: documented the env as mandatory, test/lint commands with activation, added the docs index.
- **Files:** `AGENTS.md` (new), `LINTING.md`, `pyproject.toml`, `environment.yml`, `.github/workflows/ci.yml`, `INSTALLATION.md`, `docs/local-environment.md`, `docs/README.md`
- **Depends on:** T-69
- **Acceptance:** `python -m pytest -q -rs` in env `ct-viewer` ends with "0 skipped"; `flake8` (project ignore set), `black --check`, `isort --check-only` run in the same env without errors.
- **Status:** ✅ Done (Nov 12, 2026) — Env 3.11.18 with parallelproj, torch, nibabel, flake8/black/isort. Suite: **301 passed, 0 skipped** (~25–40 s), previously 293 passed / 2 skipped with system Python or 297/4 in the env without nibabel. `flake8 --count` = 0, `black --check` 60 files unchanged, `isort --check-only` exit 0. Additional finding: `.[cpu]`/`.[gpu]` existed only in the docs, never in `pyproject.toml`; `pip install -e ".[bogus]"` does not warn and installs nothing — the docs now use the conda commands.

## Phase 4 — Deploy (day 6)

### `[x]` T-40 - Dockerfile
- **Files:** `../Dockerfile`, `.dockerignore`
- **Depends on:** T-03, T-22
- **Acceptance:** Multi-stage, no Torch/CUDA, non-root user, image < 400 MiB, starts without a mount in demo mode, data guard from T-03 active.

### `[x]` T-41 — CI
- **Files:** `.github/workflows/ci.yml`
- **Depends on:** T-31, T-40
- **Acceptance:** Lint + tests on every PR; data guard runs; push to GHCR only on `main` and tags; PRs build without pushing.
- **Status:** ⚠️ Partial (Nov 17, 2026) — lint, tests, and the data guard run; a GHCR push job **does not** exist in `ci.yml`. See T-105 for publishing.

### `[x]` T-42 - README
- **Files:** `README.md`
- **Depends on:** T-04, T-40
- **Acceptance:** Option A (phantom) and option B (own AAPM data) separated; screenshot shows the phantom; sentence about not redistributing challenge data included.

### `[x]` T-43 - Requirements
- **Goal:** Define project dependencies.
- **Files:** `requirements.txt`, `requirements-dev.txt`
- **Depends on:** –
- **Acceptance:**
  - `requirements.txt`: pydicom, numpy, streamlit, pyvista (or plotly for 3D)
  - `requirements-dev.txt`: pytest, flake8, black, isort
  - Dockerfile uses `requirements.txt`

### `[x]` T-44 — Deployment
- **Goal:** Publish the app.
- **Options:** GHCR, Streamlit Cloud, HuggingFace Spaces
- **Files:** `.github/workflows/deploy.yml` (optional)
- **Depends on:** T-40, T-41, T-42
- **Acceptance:**
  - Docker image is pushed to GHCR (on push to main)
  - OR: link to the deployed Streamlit Cloud app in the README
- **Status:** ✅ Done (local), ⚠️ Docker deferred (T-71)

## Phase 5 — Projection Geometry (Oct 26, 2026)

### `[x]` T-50 — ProjectionGeometry dataclass
- **Goal:** Geometry class for cone-beam CT projection data.
- **Files:** `src/visualization/geometry.py`
- **Depends on:** –
- **Acceptance:** Dataclass with all fields (sdd, sid, n_det_cols, n_det_rows, etc.), validation, computed properties (collimation_width, fan_angle, cone_angle).
- **Status:** ✅ Done (Oct 26, 2026)
- **Implementation:** ProjectionGeometry with all required fields, __post_init__ validation, computed properties

### `[x]` T-51 — YAML loader
- **Goal:** Load geometry from YAML file.
- **Files:** `src/visualization/geometry.py`
- **Depends on:** T-50
- **Acceptance:** `load_geometry_from_yaml()` loads all parameters from YAML.
- **Status:** ✅ Done (Oct 26, 2026)

### `[x]` T-52 — TXT loader (Mayo Clinic format)
- **Goal:** Load geometry from Mayo Clinic TXT format.
- **Files:** `src/visualization/geometry.py`
- **Depends on:** T-50
- **Acceptance:** `load_geometry_from_txt()` parses Mayo Clinic format.
- **Status:** ✅ Done (Oct 26, 2026)

### `[x]` T-53 — Geometry unit tests
- **Goal:** Tests for ProjectionGeometry and loaders.
- **Files:** `tests/unit/test_geometry.py`, `tests/unit/test_geometry_yaml.py`, `tests/unit/test_geometry_txt.py`, `tests/unit/test_geometry_trajectory.py`
- **Depends on:** T-50
- **Acceptance:** All tests pass.
- **Status:** ✅ Done (Oct 26, 2026)

## Phase 6 — Projection geometry in 3D (Oct 26, 2026)

### `[x]` T-54 — Geometry loader for user files
- **Goal:** Load projection geometry from user files.
- **Files:** `src/visualization/loaders/projection.py`
- **Depends on:** T-52
- **Acceptance:** `load_projection_geometry(txt_path)` function available.
- **Status:** ✅ Done (Oct 26, 2026)
- **Implementation:** Wrapper around load_geometry_from_txt

### `[x]` T-55 — Geometry-based source/detector in 3D plot
- **Goal:** 3D plot shows source/detector based on ProjectionGeometry.
- **Files:** `src/visualization/volume3d.py`
- **Depends on:** T-54
- **Acceptance:** 
  - `get_source_position(geometry, source_angle)` 
  - `get_detector_position(geometry, source_angle)`
  - `get_trajectory_positions(geometry, n_projections)`
- **Status:** ✅ Done (Oct 26, 2026)

### `[x]` T-56 — UI for projection geometry in app
- **Goal:** UI to load the geometry file and adjust downsampling.
- **Files:** `src/visualization/app.py`
- **Depends on:** T-54, T-55
- **Acceptance:**
  - File uploader for geometry TXT
  - Downsample dropdown (N = 1000, 100, 10, 1)
  - Show trajectory in 3D plot
- **Status:** ✅ Done (Oct 27, 2026)

### `[ ]` T-56a — Directory picker UI (future)
- **Goal:** Better folder selection with `streamlit-explorer` DirPicker.
- **Files:** `src/visualization/sidebar.py`
- **Depends on:** T-20
- **Acceptance:** Replaces text_input with a graphical folder dialog.
- **Implementation:**
  ```python
  from streamlit_explorer import DirPicker
  # Replace st.text_input("DICOM Folder") with DirPicker
  ```

- **Status:** ❌ Dropped (Nov 13, 2026) — `st.text_input` remains; demo/restore flows reduce the need, no new dependency (`streamlit-explorer`).

## Phase 7 — Docker self-deployment (Nov 13: CI route instead of local Docker)

### `[x]` T-71 — Review/update Dockerfile
- **Goal:** Prepare Dockerfile for self-deployment.
- **Files:** `Dockerfile`
- **Depends on:** T-40
- **Acceptance:** Non-root user, correct path to app.py, health check.
- **Status:** ✅ Done (Oct 29, 2026) — install order fixed (README + src before pip install)
- **Open:** Build verification (see T-73)

### `[x]` T-72 — Create .dockerignore
- **Goal:** Exclude unwanted files from the Docker build.
- **Files:** `.dockerignore`
- **Depends on:** –
- **Acceptance:** No .dcm, .npy, __pycache__, .git in the image.
- **Status:** ✅ Done (Oct 29, 2026) — additionally excluded docs, tests, scripts, IDE/cloud folders

### `[ ]` T-73 — Build and verify Docker image in CI
- **Goal:** Verify the image without installing Docker locally (route decision Nov 13, 2026).
- **Files:** `.github/workflows/ci.yml`, `Dockerfile`
- **Depends on:** T-71, T-72
- **Acceptance:**
  - `:slim` (`docker build .`, viewer without projection) starts, port 8501 responds, image < 400 MiB.
  - `:full` (`--target full`, customer image with parallelproj + torch CPU) starts, port 8501 responds, and the build fails if `PARALLELPROJ_AVAILABLE` is not `True` (smoke test in the Dockerfile). Size ~1.6 GB, so the 400 MiB limit applies only to `:slim`.
  - No local build needed.
- **Status:** ⚠️ Open (Nov 17, 2026) — the Dockerfile now has the `slim`/`full` targets including a build-time smoke test, but it is **unverified**: no Docker is installed on this machine, and the CI job is still missing.

### `[ ]` T-74 — Create run script
- **Goal:** Convenience script for starting the container.
- **Files:** `scripts/run-docker.sh`, `scripts/run-docker.ps1`
- **Depends on:** T-73
- **Acceptance:** Script builds `--target full`, mounts a data directory read-only, and starts the container on port 8501.
- **Status:** ⚠️ Both scripts exist (Nov 17, 2026); `run-docker.ps1` builds `full`, mounts `-v <daten>:/data:ro`, and polls `/_stcore/health` — syntax checked, running against real Docker is still pending (no Docker on the machine).

## Phase 8 — Forward Projection with Parallelproj (Oct 27, 2026)

### `[x]` T-61 — Add parallelproj dependency
- **Goal:** Add parallelproj as a dependency.
- **Files:** `requirements.txt` or `pyproject.toml`
- **Depends on:** –
- **Acceptance:** `import parallelproj` works.
- **Status:** ✅ Done by design (Nov 13, 2026) — `parallelproj` is conda-forge-only and cannot be a pip extra (D-22); documented as mandatory in `AGENTS.md`/`environment.yml`, installation only in env `ct-viewer`.

### `[x]` T-62 — Forward projection module
- **Goal:** Forward projection function with parallelproj.
- **Files:** `src/backend/forward_project.py` (formerly `src/visualization/forward_project.py`)
- **Depends on:** T-61, T-50, T-10
- **Acceptance:** `forward_project(volume, geometry)` returns projections.
- **Status:** ✅ Done — module with fallback (zeros) + `parallelproj` path; tests green.

### `[x]` T-63 — Implement parallelproj forward projection
- **Goal:** Actual implementation with parallelproj (PyTorch).
- **Files:** `src/backend/parallelproj/` (implementation), `src/backend/forward_project.py` (entry point)
- **Depends on:** T-62
- **Acceptance:** Generate synthetic projections from volumes.
- **Status:** ✅ Done (Nov 4, 2026) — cone beam via `ListmodePETProjector` (joseph3d), geometry/orientation verified (0° four-region test).

### `[x]` T-79 — Non-contiguous projection selection fix
- **Goal:** `forward_project` must map arbitrary `proj_indices` (e.g. downsample `[0, 10, 20]`) correctly to the matching gantry angles.
- **Files:** `src/backend/forward_project.py`, `src/backend/parallelproj/geometry.py`
- **Depends on:** T-63
- **Acceptance:** `calculate_xray_beam_list(projection_indices=...)` computes only the selected angles; result matches the corresponding selection from the full projection.
- **Status:** ✅ Done (Nov 6, 2026) — test `test_forward_project_selected_projection_indices_match_full`; downsample/range selections now work without `IndexError`.

### `[x]` T-80 — HU ↔ attenuation with energy selection (FP basis)
- **Goal:** Make CT display switchable between HU and linear attenuation, with monoenergetic energy selection. Forward projection is based on attenuation, not HU.
- **Files:** `src/backend/attenuation.py`, `src/visualization/display_units.py`, `src/visualization/app.py`, `src/visualization/projection_panel.py`
- **Depends on:** T-63, T-70
- **Model:** water-equivalent, monoenergetic — `μ(E) = μ_Wasser(E) · (1 + HU/1000)`. `μ_Wasser(E)` from NIST tables (liquid water, 30–150 keV, log-log interpolated). No beam-hardening correction.
- **Acceptance:**
  - Toggle **Display Unit: HU / Attenuation (1/cm)** in "Slice Options", energy slider 30–150 keV (default 70)
  - Window presets and slider limits account for it
  - `hu_to_mu` / `mu_to_hu` / `hu_window_to_mu` / `volume_to_mu` / `volume_for_projection`
  - Forward projection accepts **only** attenuation (`1/mm`/`1/cm`) and rejects HU with `ValueError`
  - "Real vs Simulated" tab converts the volume before projection and offers an energy slider
- **Status:** ✅ Done (Nov 6, 2026) — `volume_for_projection()` returns `1/mm` because parallelproj integrates rays in mm (1/cm would be off by a factor of 10). Tests: `test_attenuation.py`, `test_display_units.py`, `test_forward_project.py`, `test_projection_panel.py`.

### `[x]` T-108 — Forward projection progress (x/y projections)
- **Goal:** "Run Forward Projection" shows x/y projections instead of just a spinner so a run over the full geometry (up to 2304 projections) has visible progress.
- **Files:** `src/backend/forward_project.py` (chunking + `progress=` callback), `src/visualization/projection_panel.py` (`st.progress` + text), `tests/unit/test_forward_project.py`
- **Depends on:** T-63, T-79, T-104
- **Implementation:**
  1. `forward_project(..., progress=callback(done, total))` projects in chunks (`min(32, n_projs // 10)` projections, so ~10 updates) instead of a single joseph3d call; the zeros fallback reports once `(n, n)`.
  2. The helix centering receives `n_projections_total or n_projs`, otherwise each chunk would re-center to its own length (the helix test covers this).
  3. The UI renders a progress bar with "Forward projecting x/y projections" and removes it after the run.
- **Acceptance:** `done` increases monotonically and ends at `total`; the result is identical to an unchunked run; the UI shows the counter.
- **Status:** ✅ Done (Nov 19, 2026) — new test `test_forward_project_reports_progress_and_chunking_is_transparent` (callback sequence + chunk result == single projection); helix tests cover the centering. Test bar 362 → 363.

### `[x]` T-08-01 — Device-independent forward projection (real CUDA support)
- **Goal:** Forward projection runs on CUDA without `TypeError: can't convert cuda:0 device type tensor to numpy`; CPU and GPU return the same result within a measured float32 tolerance.
- **Background:** `forward_project` defaults to `use_cuda=True`, the UI checkbox is on, and `ConeBeamGeometry.calculate_xray_beam_list(dev="cuda")` creates CUDA tensors. `ConeBeamProjector` calls `np.asarray` on these in `__init__`, `apply`, and `adjoint` — audit finding #1, reproduced on Nov 19, 2026 on 8× RTX A6000: first run py3.12 + `parallelproj 2.0.2`/cuda130, 340 passed / 19 failed; after correcting the version, py3.11 + `parallelproj 1.10.2`/cuda129 with the same cause, 370 passed / 20 failed / 0 skipped. A GPU-built `libparallelproj` could not handle CPU input in the 2.0.7 run: with `CUDA_VISIBLE_DEVICES=""` 336 passed / 23 failed, `cudaSetDevice failed`; for 1.10.2 the same run after the fix yielded 398 passed / 0 skipped, so the OpenMP fallback kicks in there. Details in `docs/superpowers/specs/2026-11-19-gpu-forward-projection-design.md` (chapter "Evidence").
- **Version decision (Nov 19, 2026):** The apparent deadlock ("py3.11+1.3.5 won't import, the app needs 2.x, 2.x has no py3.11 builds") came from an incorrect pin in INSTALLATION.md. Verified in the local env: py3.11.18 + `parallelproj` **1.10.2** + `libparallelproj` 1.10.2 (cpu); `parallelproj.projectors.ListmodePETProjector` and `backend.parallelproj` import. 1.10.x also has CUDA builds (`cuda129*`/`cuda130*`), 2.x requires py3.12 and is not needed. `environment.yml` now pins 1.10.x.
- **Files:** `src/backend/parallelproj/projector.py` (conversion boundary), `src/backend/forward_project.py` (device pass-through), `tests/unit/test_parallelproj.py`, `tests/unit/test_forward_project.py`, `tests/integration/test_projection_workflow.py`, `scripts/verify_forward_projection.py`, `scripts/forward_projection_plot.py`, `environment.yml`, `INSTALLATION.md`, `docs/audit-2026-11-13-findings.md`, `AGENTS.md`
- **Depends on:** T-63, T-79, T-91, T-108
- **Implementation:**
  1. Clarified the upstream contract of `parallelproj` 1.10.2 from the installed source: `joseph3d_fwd` decides based on the **image array**. Host numpy takes the hybrid route (CUDA library if devices are visible, otherwise OpenMP), CUDA torch needs `cupy`. Host numpy is therefore the CUDA route without a new dependency; per the source `CUDA_VISIBLE_DEVICES=""` falls back to OpenMP and was confirmed on the A6000 with 398 passed / 0 skipped.
  2. Replaced `_as_numpy_xyz` with `_as_host_array` / `_to_operator_input` / `_from_operator_output`; `__init__`, `apply`, and `adjoint` now use only these. Every `np.asarray` on a possibly CUDA tensor is gone; input remains `float32`, `(n, 3)`, contiguous; shape/order of the projections unchanged.
  3. No `device` argument to `ConeBeamProjector`: with host-numpy input it would be unused. `dev` still only selects where the LOR geometry is created; the volume remains host-numpy because parallelproj makes the copy to the device itself. Chunking (32), helix centering, and progress callback unchanged.
  4. Four tests without new skip guards in `tests/unit/test_parallelproj.py`: fake device tensor with a throwing `__array__`, `_from_operator_output`, stubbed `ListmodePETProjector`, and an available-device LOR comparison (`cuda:0` if present, otherwise `cpu`). Suite in `ct-viewer`: 398 passed, 0 skipped (with Git Bash; without Bash the 4 documented `test_release_push` failures).
  5. On a real GPU: suite (0 skips), run with `CUDA_VISIBLE_DEVICES=""`, VRAM peak, browser run with the checkbox on/off; write the results into the status. Real CUDA kernels run only here — manually, with a status entry (precedent T-109/T-83), no skip guard.
  6. Helper scripts select CUDA automatically (like the app) and have `--cpu`; they print the LOR device and the CUDA devices seen by parallelproj. The UI help now says the checkbox only controls the LOR geometry, not the kernel. INSTALLATION.md and audit #1 are at the verified state; test bar in AGENTS.md 394 → 398.
- **Acceptance:** Suite in CPU and GPU env with 0 skips each; CPU results bit-identical to before; GPU results identical within the measured tolerance; browser verification on the GPU machine documented. No changes to the Docker image or CI (both remain CPU).
- **Status:** ✅ Done (Nov 19, 2026) — conversion boundary in `projector.py`, 4 new tests, suite **398 passed / 0 skipped** on CPU (locally without Git Bash the 4 documented `test_release_push` failures) and **398 passed / 0 skipped** in the GPU env (py3.11.18 + `parallelproj 1.10.2` + `libparallelproj 1.10.2=cuda129` + `pytorch 2.9.1=cuda129` + `cuda-toolkit 12.9.2`, 8× RTX A6000, commit `d184122`). GPU gate: `CUDA_VISIBLE_DEVICES=""` also 398 / 0 (OpenMP fallback confirmed, error #2 does not apply to 1.10.2); full geometry `(60, 192, 512)` with 36.8 MB `torch.cuda.max_memory_allocated` / 386 MB `nvidia-smi` delta; checkbox on/off via the projection API bit-identical and non-null (sum 20.4678, max 0.09999), Streamlit on the GPU machine projects with the fix. Audit #1 → `fixed`, INSTALLATION.md "verified". Spec `docs/superpowers/specs/2026-11-19-gpu-forward-projection-design.md`, plan `docs/superpowers/plans/2026-11-19-gpu-forward-projection.md`.
- **See also:** Audit finding #1 (`docs/audit-2026-11-13-findings.md`), INSTALLATION.md "GPU setup".

### `[x]` T-08-02 — Source Z offset in forward projection
- **Goal:** `ProjectionGeometry.source_offset_z` shifts not only the 3D trajectory but also the simulated rays.
- **Background:** The UI knows `Source Offset Z (mm)` and `volume3d` moves the source along with it, but the projector ignored the value: `calculate_xray_beam_list` used only `z_offset_mm` (volume center) and the helix feed. Simulated and measured projections could therefore be offset in z.
- **Files:** `src/backend/parallelproj/geometry.py`, `src/backend/forward_project.py`, `src/visualization/volume3d.py`, `tests/unit/test_parallelproj.py`, `tests/unit/test_forward_project.py`, `docs/geometry.md`, `docs/superpowers/specs/2026-11-12-3d-view-real-world-origin-design.md`, `AGENTS.md`
- **Depends on:** T-63, T-104
- **Implementation:**
  1. `calculate_xray_beam_list(..., source_offset_z_mm=0.0)` adds the offset to the per-projection z; source and detector share it, the rotation remains unchanged.
  2. `forward_project` passes `geometry.source_offset_z` through; `get_detector_position` in `volume3d` follows as well (previously only the source).
  3. Tests: LOR start/end shift in z without x/y change; `source_offset_z` changes the FP result; FP ↔ 3D trajectory also agree with an offset.
- **Acceptance:** Offset 0 remains unchanged; suite green, 0 skips; test bar adjusted.
- **Status:** ✅ Done (Nov 19, 2026) — `source_offset_z_mm` in `calculate_xray_beam_list` shifts source and detector; `forward_project` passes the field through, `get_detector_position` follows in the 3D view. New tests: LOR offset without x/y change, FP result changes with the offset, FP ↔ 3D trajectory also with offset (existing test extended). Offset 0 remains unchanged. Suite 390 passed, 0 skipped.

## Phase 9 — Sinogram & measurement data

### `[x]` T-64 — Sinogram loader with selection
- **Goal:** Load sinogram data with row/col/projection selection.
- **Files:** `src/backend/loaders/sinogram.py`
- **Depends on:** –
- **Acceptance:** `load_sinogram()` with SelectionConfig.
- **Status:** ✅ Done (Nov 4, 2026) — node `src/backend/loaders/sinogram.py`; format support numpy (.npy/.npz), NIfTI, DICOM; selection all/central/range/downsample/custom; `axis_order` changeable after loading (in-memory transpose or disk re-read). See spec `docs/superpowers/specs/2026-11-04-sinogram-loader-design.md`.

### `[x]` T-65 — DICOM lazy loading
- **Goal:** Lazy loading for helical DICOM data.
- **Files:** `src/backend/loaders/sinogram.py`
- **Depends on:** T-64
- **Acceptance:** Load only required rows/projections.
- **Status:** ✅ Done (Nov 4, 2026) — `scan_dicom_sinogram()` (header-only scan) + `_load_dicom`; only the selected projections are read (pixel arrays of non-selected frames are never loaded). See spec `docs/superpowers/specs/2026-11-04-sinogram-loader-design.md`.

### `[x]` T-66 — Update loaders __init__.py
- **Goal:** Export the sinogram loader.
- **Files:** `src/backend/loaders/__init__.py`
- **Depends on:** T-64
- **Acceptance:** `from backend.loaders import load_sinogram` works.
- **Status:** ✅ Done (Nov 4, 2026) — Exports `SelectionConfig`, `SinogramData`, `load_sinogram`, `resolve_indices`, `scan_dicom_sinogram`.

### `[x]` T-90 — Sinogram axis order also applies to DICOM folders and immediately

- **Goal:** The "File axis order" selection in the Measurements panel must actually reorient the loaded image — for every format path and without a second click on "Load Measurements".
- **Background (reported bug):** With a DICOM projection folder the selection had no effect. `_load_dicom` accepted `axis_order` but never used it and wrote `source_axis_order=("proj","row","col")` as a constant; the setter then fell into the re-read branch, which went through `_load_dicom` again — the selection was ineffective everywhere. For `.npy`/NIfTI the order was applied correctly, but only on the next click on "Load Measurements" because the selectbox value was read only in the `if clicked:` branch.
- **Implementation:**
  1. `_load_dicom` passes `axis_order` to `_finish_sinogram`; the native DICOM stack `(proj,row,col)` is transposed according to the declaration (e.g. `proj → col → row` ⇒ frames `(n_rows,n_cols)` → `(n_cols,n_rows)`). Row/column selection remains canonical.
  2. Lazy read is preserved when `proj` is the first file axis (then projection selection is still resolved header-only); with any other order the "projections" are no longer on the files, so all frames are read and the selection is resolved canonically.
  3. `apply_axis_order_change()` in the UI applies the selection immediately via the existing `SinogramData.axis_order` setter (in-memory for a full load, otherwise re-read) and is a no-op if the order is unchanged.
  4. Setter extended with the case "no raw array, no `path`" (in-memory generated data): pure transposition between the old and new declaration via `_reorder_canonical`.
- **Files:** `src/backend/loaders/sinogram.py`, `src/visualization/projection_panel.py`, `tests/conftest.py` (fixture variant `graded=True`), `tests/unit/test_sinogram_loader.py`, `tests/unit/test_projection_panel.py`, `tests/integration/test_ui_smoke.py`
- **Depends on:** T-64, T-65
- **Acceptance:** A DICOM folder with declared order `("proj","col","row")` yields `data.shape == (n_proj, n_cols, n_rows)` and `source_axis_order` as declared; changing after load reorients; the UI applies the selection without another load click.
- **Status:** ✅ Done (Nov 12, 2026) — 5 new loader tests, 3 helper tests, 1 UI test. Verified with artificial DICOM series (3 frames, 4×6, each frame with its own gradient so a transpose is visible): `proj,row,col` → `(3,4,6)`, `proj,col,row` → `(3,6,4)`, setter reversible back and forth. `_reorder_canonical` additionally checked against a full re-derive over all 36 order transitions (0 deviations). Full suite: 301 passed, 0 skipped.

### `[x]` T-92 — Sinogram loader: lazy subset reads for large files
- **Goal:** Read subset selections (rows/columns/projections) from large `.npy`/NIfTI files without loading the whole file into RAM — per the mmap/dataobj slices planned in `docs/superpowers/plans/2026-11-04-sinogram-loader.md` but never implemented. DICOM remains unchanged (T-65 already reads only the selected projections, frame by frame).
- **Files:** `src/backend/loaders/sinogram.py`, `tests/unit/test_sinogram_loader.py`, `docs/superpowers/specs/2026-11-12-sinogram-lazy-subset-reads-design.md` (new)
- **Depends on:** T-90
- **Implementation:**
  1. `.npy`: subset → `np.load(path, mmap_mode="r")`; the existing `_apply_selection` (transpose + `np.ix_`) materializes only the selection, the rest of the file is never read. Full selection stays on the eager path (`_raw_file_order` keeps the raw array for the in-memory `axis_order` derivation). `.npz` (zip container) cannot be memory-mapped — remains eager.
  2. NIfTI: each file axis whose canonical mode can be expressed as a basic slice (`central`/`range`/`downsample`) is pre-sliced on disk via `img.dataobj[slice_tuple]` before materializing (one read, only the selected region); pre-sliced axes are set to `"all"` in `applied_selection` — the same pattern as in the DICOM loader. `custom` index lists need fancy indexing that the proxy cannot do (verified in nibabel 5.5.0: `ArrayProxy`/`slicer` throw "Cannot handle fancy indexing") → full read path as before.
  3. Validation is preserved: invalid `range_` (empty/out of bounds) are not pre-sliced, so `resolve_indices` still raises `IndexError`/`ValueError` — a `slice` would silently clamp out-of-bounds. New helpers: `_is_full_selection` (also used by `_finish_sinogram` instead of the duplicate condition), `_selection_axis`, `_mark_axis_all`, `_basic_slice_for_axis`.
- **Acceptance:** Subset loads return exactly the data of the eager variant; tests demonstrate mmap (spy on `np.load`: `mmap_mode="r"` for subsets, `None` for full selection) or a basic-slice read (spy on `ArrayProxy.__getitem__`: one slice tuple, never a full read); full selection and error contracts unchanged; suite green without new skips.
- **Status:** ✅ Done (Nov 12, 2026) — 10 new tests (3 numpy/npz, 7 NIfTI including downsample, multi-axis and transposed subset). `test_sinogram_loader.py`: 48 passed. `SinogramData.lazy` remains `False` (the selection is materialized after load; lazy is read-time, not access-time) — chunk-wise streaming through forward projection remains out of scope. `SinogramData`/UI/`forward_project` unchanged.

### `[x]` T-93 — Dummy measurement: 3D Shepp-Logan FP + scatter + noise
- **Goal:** An artificial "measured" sinogram for the demo phantom — 3D Shepp-Logan forward projection + scatter + Poisson noise — at the push of a button in the Measurements panel, as a coherent demo trio (volume + geometry + measurement) for sinogram-inspection comparison without real measurement data.
- **Background:**
  - The demo phantom is already in standard head size (~138 × 184 × 180 mm in the 192-mm FOV, pinned by `test_head_dimensions_match_phantom_geometry`); the dummy measurement uses exactly this size, not a shrunken toy volume.
  - The default geometry (64 detector rows × 1 mm) covers only ~32 mm in z at the isocenter plane — a head-sized phantom would be cut down to a slab. The dummy geometry (192 rows × 2 mm, 512 columns × 1 mm, 60 views/rotation) covers 192 mm in z and sees the whole head.
  - Measured beforehand (CPU-only, no CUDA in `ct-viewer`): FP of the standard phantom ≈ 10–20 s, scatter+noise ≈ 3 s. Without caching every click would re-project.
- **Implementation:**
  1. `create_dummy_geometry()` in `src/visualization/phantom.py`: head-sized dummy CBCT geometry (see above).
  2. `create_dummy_measured_sinogram()`: FP of the phantom converted HU→1/mm → ideal line-integral stack; scatter as a Gaussian-smoothed copy of the primary transmission (SPR ratio, sigma in mm at the detector, converted per axis), added in the intensity domain (scatter adds photons, so the measured line integral is lower — contrast loss/cupping direction); Poisson counting noise with `i0` incident photons per ray, photon starvation floors at one count. Result as `SinogramData` (format `"synthetic"`, canonical, no file — the T-90 setter branch transposes in memory).
  3. **Ideal FP cached on disk** (`data/cache/dummy_fp_standard.npz`, gitignored; fingerprint from geometry + energy + cache version): first generation ~13–23 s, every further click/app start ~3.5 s. Only the standard-phantom path is cached; scatter/noise remain live so `spr`/`i0`/`seed` never re-project. No committed binary files (CI data guard, hard rule).
  4. Phantom centered on the rotation axis (origin ≈ (−95.6, −95.6, −94.5) mm): the parallelproj circle rotates around the world origin, and the demo default origin (0,0,0) parks the head in the +x/+y/+z octant — outside the FOV and half outside the cone (measured beforehand, see preview). The shared demo default remains unchanged (separate quirk, its own task candidate).
  5. UI: button "🎲 Generate dummy measurement" in the Measurements expander; sets volume + geometry (`geometry_is_default=False`, `geometry_loaded_original`) + measurement in session state and presets the FP selection to "all" — one click on "Run Forward Projection" reproduces the measurement shape exactly, and the difference and metrics are immediately available. The empty-state hint in the inspection tab points to the button.
- **Files:** `src/visualization/phantom.py`, `src/visualization/projection_panel.py`, `src/backend/loaders/sinogram.py` (comment: `"synthetic"` format), `tests/test_dummy_measurement.py` (new, 16 tests), `tests/integration/test_ui_smoke.py` (3 tests, generator stubbed), `docs/superpowers/specs/2026-11-12-dummy-measured-sinogram-design.md` (new)
- **Depends on:** T-67, T-69, T-90
- **Acceptance:** The generator returns `(ppr, rows, columns)` float32, finite values, reproducible with a seed; `spr=0` is pure Poisson noise around the ideal FP (mean ≈ 0), `spr>0` systematically lowers the measured line integrals; photon starvation floors at `ln(i0)`; an axis change transposes in memory reversibly; cache round-trip bit-identical, invalidated on geometry/energy change, custom volumes never write; the UI button sets the coherent trio and presets the FP selection. Full suite green, 0 skips.
- **Status:** ✅ Done (Nov 12, 2026) — 19 new tests (16 unit + 3 UI stub). Re-measured in `ct-viewer` (CPU-only): first generation 12.6 s (incorrect origin) or 19.5 s (centered, whole head in cone), cache hit 3.2 s, cache 4.0 MB compressed; the preview confirms a centered, rotating head with skull rim, scatter halo and noise grain. Lint: flake8 0, black/isort clean.

### `[x]` T-98 — Measurement loading loads the whole file ("All" instead of downsample default)
- **Goal:** "Load Measurements" used the shared sample-options selection with FP-friendly downsample defaults (proj 100, row 4, col 8) — a file with 2304 projections was silently subsampled to (24, 16, 64) (user report: "default measurement loading in sidebar: All instead of 2304"). Now the loader always loads the whole file; the sample options in the tab only control forward projection.
- **Files:** `src/visualization/projection_panel.py` (loader selection = full; `read_shared_selection`/`default_sample_selection` removed; sample-options caption and shapes-differ hint adjusted), `tests/integration/test_ui_smoke.py` (redundant `_select_all_samples`/`_restore_sample_defaults` calls removed; app fixture now also seeds the dataclass default geometry)
- **Depends on:** T-93, T-96 (sample-options refactor)
- **Implementation:**
  1. The loader builds `build_selection_config()` (all axes "all") instead of `read_shared_selection()` — the shape readout shows the true shape, and the T-90 axis change can derive it in memory. For the shape comparison the FP is preset to "all" (📐 Full projection geometry) — the shapes-differ hint now says so.
  2. Removed the now-dead helpers `read_shared_selection`/`default_sample_selection`; dropped the `_select_all_samples`/`_restore_sample_defaults` test helpers (the loader always loads fully) — this also removes the module-scoped "all" leak that triggered `fp_run` clicks on the full default geometry (2304 × 64 × 512 ≈ 75 M rays) and a 90-s AppTest timeout.
  3. Test determinism: the app fixture now seeds `projection_geometry` (dataclass defaults) in addition to the volume — without the seed the app restored the machine-dependent `data/.last_geometry.json` (most recently the dummy geometry with 360 views from a form edit), and the expected FP shape depended on the machine.
- **Acceptance:** "Load Measurements" loads the whole file (load tests without sample pre-selection green, exact data); `fp_run` with downsample defaults yields (24, 16, 64) regardless of the machine cache; the sample-options caption now names only the FP. Full suite green, 0 skips.
- **Status:** ✅ Done (Nov 12, 2026) — `test_sinogram_inspection_run_button_produces_simulation` now runs deterministically in ~3 s (previously a 90-s timeout or a machine-dependent shape).

### `[x]` T-102 — Geometry carried along for all measurement formats; default geometry = dummy phantom geometry
- **Goal:** `load_sinogram` passed `geometry` through only to the DICOM path — loading a `.npy`/NIfTI measurement silently lost the geometry (`SinogramData.geometry = None`) even though the app passes the active geometry. As a result the sinogram views had no detector spacing and the geometry readouts were inconsistent. Now all three formats carry the geometry. And: without a geometry file the default geometry is now the **dummy phantom geometry** (`create_dummy_geometry()`, 60 views, 512 × 1 mm columns, 192 × 2 mm rows, SDD 1000 / SID 500, cone beam) instead of the bare dataclass defaults — the empty state and the demo remain coherent (same detector, same scan).
- **Files:** `src/backend/loaders/sinogram.py` (`_load_numpy`/`_load_nifti` with `geometry` parameter, forwarded to `_finish_sinogram`; `load_sinogram` passes it through), `src/visualization/geometry_cache.py` (`default_geometry` → cached or `create_dummy_geometry()`), `tests/unit/test_sinogram_loader.py` (+1 test: numpy loading carries the geometry), `tests/unit/test_geometry_cache.py` (fallback test for the dummy geometry)
- **Depends on:** T-98
- **Implementation:** `_load_numpy`/`_load_nifti` accept `geometry` and pass it to `_finish_sinogram`; `load_sinogram` passes it through all three paths. `default_geometry()` falls back to `create_dummy_geometry()` (lazy import, no cycle). A variant that derives `projections_per_rotation` from the projection count of the loaded file was discarded: it would be wrong for partial files (e.g. the 1-projection case) and leaked through the module-scoped UI app fixture into later tests. Follow-up: the Measurements expander gets the sampling options back as opt-in (T-98 always loaded the whole file) — a checkbox "Sample instead of the whole file" (off by default) reveals the per-axis selection (`render_selection_controls`, prefix `load`, proj default downsample 10); a sampled load reads only the selected range (lazy for .npy/NIfTI), never silently.
- **Acceptance:** `.npy` loading with `geometry=ProjectionGeometry()` → `sinogram.geometry is geometry` and `projections_per_rotation == 2304`; `default_geometry()` without cache → `create_dummy_geometry()`; existing loader tests (without geometry → `None`) remain green; UI smoke suite green (checkbox off by default, per-axis selection appears when enabled); lint clean.
- **Status:** ✅ Done (Nov 12, 2026) — suite 341 passed, 0 skipped (the correlation metric was removed separately).

## Phase 10 — Comparison simulated vs. measured

### `[x]` T-67 — Comparison module
- **Comparison:** Synthetic vs. measured projections.
- **Files:** `src/visualization/comparison.py`
- **Depends on:** T-63, T-64
- **Acceptance:** Compute MAE, RMSE, SSIM, correlation.
- **Status:** ✅ Done (Nov 6, 2026) — `compute_metrics()` + `difference_image()`; constant images return correlation 0 instead of NaN, small images use an SSIM fallback.

### `[x]` T-68 — Comparison visualization
- **Goal:** Side-by-side visualization of the comparison results.
- **Files:** `src/visualization/projection_panel.py`
- **Depends on:** T-67
- **Acceptance:** Plotly visualization with 3 columns (Synthetic | Measured | Difference).
- **Status:** ✅ Done (Nov 6, 2026) — 3-column view (Real | Simulated | Difference) plus metric tiles in the "Real vs Simulated" tab.

### `[x]` T-69 — Integration tests
- **Goal:** Tests for the complete workflow.
- **Files:** `tests/integration/test_projection_workflow.py`
- **Depends on:** T-63, T-67
- **Acceptance:** Volume → forward project → compare works.
- **Status:** ✅ Done (Nov 6, 2026) — end-to-end with real parallelproj projection, sinogram load, and metrics; runs in the `ct-viewer` env, otherwise cleanly skipped.

## Phase 11 — App & Viewer (Integration, Layout, 3D)

### `[x]` T-70 — Forward projection UI
- **Goal:** UI for forward projection and comparison in the Streamlit app.
- **Files:** `src/visualization/app.py`, `src/visualization/sidebar.py`, `src/visualization/projection_panel.py`
- **Depends on:** T-63, T-66, T-68
- **Acceptance:**
  - File upload for measured data
  - Row/col/projection selection UI
  - Run button
  - Results display (visual + metrics)
- **Status:** ✅ Done (Nov 6, 2026) — implemented as three flat tabs: `Viewer | Geometry | Real vs Simulated`.

#### T-70 detail plan (Nov 6, 2026)

### `[ ]` T-82 — Reactivate PyVista render mode (shelved)
- **Goal:** Offer the off-screen PyVista render mode in the UI again — with geometry overlay and an on/off switch, not as a static image.
- **Status:** ⚠️ Shelved (Nov 9, 2026) — the mode was removed from the UI (`render_mode` now offers only iso-surface) because `create_pyvista_volume()` renders a PNG server-side (`plotter.screenshot()` → `st.image`). A static image cannot carry an interactive switch, and the PyVista branch did not draw a geometry overlay at all. The renderer remains unchanged in `src/visualization/volume3d.py` (including the lazy-import guard `PYVISTA_AVAILABLE`) — nothing deleted, just no longer wired up. `pyvista` was removed from the Dockerfile.
- **Files (on reactivation):** `src/visualization/volume3d.py` (`create_pyvista_volume`), `src/visualization/app.py` (render-mode list + branch), `Dockerfile`, `tests/unit/test_volume3d_import.py`
- **Depends on:** –
- **Implementation (sketch):**
  1. Add the geometry overlay to the PyVista plot (source/detector/trajectory analogous to `add_trajectory_to_figure`).
  2. Provide a switch: interactively only a Streamlit `st.toggle` above the image (rerun + re-render) — or replace PyVista with `panel`/`vtk.js`/`stpyvista`, then a real in-canvas switch is possible.
  3. Install `pyvista` in `Dockerfile` again.
- **Acceptance:** Render-mode selection offers PyVista again, the overlay is visible and can be switched off, the lazy-import guard stays green.

### `[x]` T-83 — Background startup load (non-blocking start)
- **Goal:** Move the startup load out of the Streamlit script thread so the shell, sidebar, and all three tabs are usable while a series is being read.
- **Files:** `src/visualization/background_load.py` (new), `src/visualization/sidebar.py`, `src/visualization/app.py`, `tests/unit/test_background_load.py`, `tests/unit/test_startup_selection.py`, `tests/integration/test_ui_smoke.py`
- **Depends on:** T-81
- **Implementation:**
  1. Streamlit-free job registry: `start_job` / `job_state` / `reset_job` / `run_and_capture` with `threading.Lock` and a daemon thread; exactly one result per job, `run_and_capture` sets the final status in the `finally` block (no endless polling).
  2. `effective_status(status, started_at, now, deadline_s=600)` aborts jobs with a wall-clock deadline; final states are never overwritten.
  3. `@st.fragment(run_every="1s")` `render_startup_status()` polls; the `startup_polling` flag is the kill switch, because `run_every` cannot be turned off from inside. The fragment deliberately draws **no** elements (otherwise a stale "Loading data …" box remained) — the visible box is rendered by the normal script path.
  4. A result is written only when `st.session_state["volume"]` is still `None`; an explicitly loaded "Load Series" wins.
  5. `reset_job(startup_job_name())` in "Clear Cache" (the registry lives outside the session state) and a per-session job name via `startup_job_token`.
- **Status:** ✅ Done (Nov 9, 2026) — 11 unit tests (`test_background_load.py`), 4 tests for the startup policy (`test_startup_selection.py`). **Polling and interactivity are not covered by the suite**, because `run_every` does not fire under `AppTest` (1.39.1); verified in the browser. Spec: `docs/superpowers/specs/2026-11-09-background-startup-load-design.md`, Plan: `docs/superpowers/plans/2026-11-09-background-startup-load.md`.
- **Note:** The original auto-load path was removed with T-85; `render_startup_status()` remains in the code as the polling mechanism but is currently not triggered.

### `[x]` T-84 — Toggleable geometry overlay in the 3D canvas (PyVista removed from the UI)
- **Goal:** Toggle the projection geometry overlay in the 3D plot on/off without triggering a script rerun.
- **Files:** `src/visualization/volume3d.py` (`add_geometry_toggle`), `src/visualization/app.py`, `tests/unit/test_geometry_toggle.py`, `tests/integration/test_ui_smoke.py`
- **Depends on:** T-23, T-55
- **Acceptance:**
  - `updatemenus` button pair "On"/"Off" at the bottom right of the canvas (`x=0.99, y=0.02`), client-side via `visible` lists — no rerun.
  - `n_base_traces = len(fig.data)` is captured after `create_volume_figure()` and before any overlay trace; "Off" hides only source/detector, trajectory, detector planes, and central rays, never the volume.
- **Status:** ✅ Done (Nov 9, 2026, `53d4291`) — 10 unit tests in `test_geometry_toggle.py`, smoke test checks the button spec in the figure. Additionally: redundant "Show Trajectory" checkbox removed (trajectory follows the loaded geometry), load-complete message as a self-dismissing toast instead of a permanent status box, PyVista render mode removed from the UI (`Dockerfile`/`README` without `pyvista`) — reactivation remains open as T-82.

### `[x]` T-85 — No auto-load, empty state, circular scan defaults, visible direction arrows
- **Goal:** Startup and "Clear Cache" land in the same empty state, the UI is entirely English again, the geometry defaults describe a circular cone-beam scan, and the trajectory direction arrows are visible.
- **Files:** `src/visualization/app.py`, `src/visualization/sidebar.py`, `src/visualization/projection_panel.py`, `src/visualization/volume3d.py`, `src/backend/geometry.py`, `tests/integration/test_ui_smoke.py`, `tests/unit/test_geometry.py`, `tests/unit/test_geometry_trajectory.py`, `tests/unit/test_startup_selection.py`
- **Depends on:** T-83
- **Implementation:**
  1. `should_startup_load()` always returns `False`; the "Auto-load cache" checkbox is removed, caching is always active. `render_empty_state()` ("Nothing to show — load image data in the sidebar, or use the demo phantom.") offers "Load Demo Phantom"; it replaces the old welcome screen and is also shown after a failed startup.
  2. `ProjectionGeometry.pitch = 0.0` (only negative pitch is rejected) = circular scan; "Projections" starts with `projections_per_rotation` (2304, seeded from the geometry) instead of 51326; "Trajectory Downsample" starts at 1/100 so the ring does not cover the volume.
  3. Direction arrows: `sizemode="raw"` + `ARROW_LENGTH_MM = 25.0` instead of `sizemode="absolute"` with `sizeref=1` (that drew cones of one data unit, i.e. invisible); own legend entry "Direction" with Plotly's native cone swatch.
  4. Sidebar: only "Image" is open, "Projection Geometry" and "Measurements" are closed; the derived geometry values (fan/cone angle, collimation) are a compact caption instead of three large `st.metric` tiles. All visible strings English again.
- **Status:** ✅ Done (Nov 9, 2026, `c4ad84e`) — Tests: startup policy, `pitch=0.0` as a valid circular scan, 2304 default, arrow sizing and "Direction" legend entry, empty-state startup, collapsed sections, removed auto-load checkbox. Suite afterwards: **256 passed, 2 skipped** in ~16–23 s.

### `[x]` T-86 — Viewer layout: All/2D/3D switcher, stacked MPR, floating options panels
- **Goal:** Give the 3D view the majority of the viewer tab: three small MPR planes stacked on the left, large 3D view on the right, switchable to full width per side. Options panels should float so opening them does not shift any view.
- **Files:** `src/visualization/app.py` (`render_viewer_tab`), `pyproject.toml`, `tests/unit/test_viewer_layout.py` (new), `tests/integration/test_ui_smoke.py`
- **Depends on:** T-23, T-84
- **Implementation:**
  1. `st.radio(..., horizontal=True)` with `All` / `2D` / `3D`, rendered **outside** the columns — in a collapsed column it would be unreachable.
  2. Column widths from `viewer_column_spec()`: `All=[1, 2]`, `2D=[1, 0.0001]`, `3D=[0.0001, 1]`. The epsilon value renders exactly 0 px; a literal `0` is rejected by `st.columns` (`StreamlitInvalidColumnSpecError`).
  3. MPR planes in a fixed `st.container(height=VIEWER_HEIGHT_PX, border=False)`; in `2D` a 2×2 grid from two `st.columns(2)` rows instead (fourth cell empty).
  4. Both options panels as `st.popover` (Slice Options, 3D Options) instead of `st.expander`.
  5. Slice/spacing readout (`Slice N/M | Spacing (…)`) moved from the image caption into the slice options panel.
  6. Only build the 3D figure when `viewer_has_3d(view)` — in `2D` the column is 0 px wide, marching cubes would be wasted.
  7. `pyproject.toml`: `streamlit>=1.28.0` → `>=1.37.0,<1.40.0`. The old lower bound was already unachievable because `app.py` uses `@st.fragment` (GA only from 1.37).
- **Status:** ✅ Done (Nov 10, 2026, `b0687d2`) — 7 new tests (5 layout geometry in `test_viewer_layout.py`, 2 smoke tests for popovers and switcher). All three views checked on the running server: `All` 195/399 px with 3×190 px planes (stack 685 px in 700 px), `2D` 594 px full width with 3×289 px in the grid, `3D` 594 px with plot 594×700; no overflows, no page scrollbar.
- **Deviation from first draft:** `VIEWER_HEIGHT_PX` is **700** instead of 900, and the images use `use_column_width=True` instead of a fixed 260 px cap. At 900 px the Plotly canvas began 362 px below the top of the page and the scene ran out of the image; a fixed pixel cap overflows in a narrow column (measured: 260 px image in a 201 px column). Details in `docs/superpowers/specs/2026-11-09-viewer-layout-design.md` §3.3/§3.4.

### `[ ]` T-87 — Fullscreen per view (deferred)
- **Goal:** Ensure that each of the four views (3× MPR, 1× 3D) takes up the available space at the push of a button — without custom code where Streamlit already can do it.
- **Status:** ⚠️ Shelved (Nov 10, 2026) — deferred at request. The mechanisms exist and have been measured (see below), but none of the open points are being implemented now. **No code changed:** the native buttons remain as Streamlit delivers them.
- **Measurement (basis for resumption, `All` view, viewport 1112×670):**
  - **The source is Streamlit, not Plotly.** `plotly.min.js` (3.8.2) has no modebar button with "fullscreen" in its name. Streamlit injects it in `streamlit/static/js/8237.210a5ac4.chunk.js` via `config.modeBarButtonsToAdd = [{name: "Fullscreen", icon: fullscreen-expand, click: …}]`. Images get the same mechanism via `stFullScreenFrame` in `streamlit/static/js/5711.229cb7d0.chunk.js` (`state.expanded`, `fullWidth = window.innerWidth - 2*padding`).
  - **3D button:** modebar at the top right of the chart, `x=800…1024`, `y=364…390`; "Fullscreen" is the eighth and last button (after `Download plot as a png`, `Zoom`, `Pan`, `Orbital rotation`, `Turntable rotation`, `Reset camera to default`, `Reset camera to last save`). Button 24×25 px at `x=1000, y=364`. Visible on hover over the chart.
  - **MPR buttons:** one per slice, `position: absolute`, **`top: -6px`, `right: -48px`, 40×40 px**, relative to the image's `stElementContainer`. By default `opacity: 0`, `transform: scale(0)`; `.st-emotion-cache-9aoz2h:hover .e1vs0wn31 { opacity: 1; transform: scale(1) }` fades it in. So only visible on hover, not "gone".
- **Open points on resumption:**
  1. **3D fullscreen works** — checked: `399×700` → **`1088×612`** (viewport 1112×670), `_fullLayout.height` 700 → 612. `height=VIEWER_HEIGHT_PX` does not interfere, Plotly re-measures itself.
  2. **Image fullscreen does not scale up the image** — the frame correctly gets `{width: 1112, height: 670}` (`190×190` → `1112×670`, `position: fixed`), but `st.image` writes its width as a fixed inline style when rendering (`style="width: 189.86px"`) and does not read the new size. The `<img>` stays at **256×256**. Remedy: upscale the image beforehand or use `st.dialog(width="large")` with a custom render path.
  3. **Hover button protrudes into the 3D column** — `right: -48px` lets it stick out 48 px beyond the image edge: MPR column ends at `x=606`, button up to `x=654`, 3D column starts at `x=627` → **27 px overlap** per plane, and with `z-index: 101` the button wins clicks in this strip. Options: `overflow: hidden` on the MPR container (clips the button), accept the overlap (only visible on hover), or a dedicated button per column.
  4. **Two interaction patterns for one mechanism** — image fullscreen is a hover button at the image edge, 3D fullscreen lives in the chart menu. A uniform "⛶" button per column would be more consistent.
  5. **MPR fullscreen only scales the container**, not the slice sliders. A fullscreen slice viewer with sliders would be `st.dialog(width="large")`.
  6. **Test note:** image fullscreen sets `position: fixed` + z-index 1000050; after switching, the page must be reloaded, otherwise the `stFullScreenFrame` wrappers stay stuck at 0×0 (observed during measurement). Relevant for automated tests.
- **Files (on resumption):** `src/visualization/app.py` (`render_viewer_tab`), `tests/integration/test_ui_smoke.py`
- **Depends on:** T-86

### `[x]` T-88 — Slice options panel: keep readout lines consistent when switching volumes
- **Goal:** The per-plane readout in the slice options popover must not point to stale slice indices when the volume dimensions change.
- **Background:** With T-86, the readout reads indices from `raw_slices`, which is built from `st.session_state` **before** the popover; the sliders in the popover write the same keys. The order (clamp → `extract_slice` → slider → readout) is therefore correct, but only because of the call order in `render_viewer_tab()`.
- **Check:** Loaded volumes with `(64,256,256)`, `(20,50,60)`, `(60,20,30)`, `(10,10,10)` one after another in the browser/`AppTest` — no exception, no index above the respective maximum (readout shows e.g. `20/20`, `20/60`, `10/10`).
- **Files:** `src/visualization/app.py` (unchanged), `tests/unit/test_app_integration.py`
- **Depends on:** T-86
- **Acceptance:** A test loads volumes with different shapes one after another and checks that the readout index is always `<=` the respective maximum and that no `IndexError`/widget-key error occurs.
- **Status:** ✅ Done (Nov 10, 2026) — behavior was already correct; `test_switching_to_a_smaller_volume_keeps_indices_valid` now pins it against regressions (19 tests in `test_app_integration.py`).

### `[x]` T-89 — Align plan doc with the actual implementation
- **Goal:** `docs/plan.md` should correctly describe the state of the viewer; several notes are outdated due to T-86.
- **Outdated spots (corrected in this task):**
  - "Implementation Notes → 3D Visualization Features": "Layout | Container pattern - 3D plot above options in sidebar" — replaced by `All`/`2D`/`3D` plus floating panels.
  - "Key Functions in app.py": `plot_slot` no longer exists — replaced by `viewer_column_spec()` / `viewer_has_mpr()` / `viewer_has_3d()`.
  - "Open Questions → Solved (days 4-7)": mentioned "Slice Options Expander for MPR" — now noted as a popover.
- **Files:** `docs/plan.md`
- **Depends on:** T-86
- **Acceptance:** No more references to `plot_slot`, "Expander", or "plot above options"; the viewer notes describe `All`/`2D`/`3D` and the popovers.
- **Status:** ✅ Done (Nov 10, 2026) — corrected the three spots, additionally added two risk rows (stack overflow, 3D below the fold) and a "Solved (2026-11-10)" block.

### `[x]` T-94 — 3D view: real world coordinate system (origin + spacing of the FP)
- **Goal:** The 3D plot must draw the volume in the same world coordinate system in which the forward projection computes — real DICOM origin, real spacing — so that the geometry overlay (source path, detector plane, central rays) and the rendered phantom agree with the simulated projections. Reported error: the 3D plot showed the central ray through the center of the phantom, while the simulated FP showed the phantom at the top of the detector.
- **Background:**
  - `create_volume_figure()` positioned the volume mesh schematically centered on the world origin point and completely ignored `Volume.origin`; the FP places voxel `[0, 0, 0]` (in `(x, y, z)` order) at the real origin. With the demo default origin (0,0,0), the head sits in the `+x/+y/+z` octant: the FP sees the phantom above the rotation axis (phantom at the top of the detector), the 3D plot pretended it was centered — hence the inconsistency.
  - Second discrepancy: `get_detector_position()` drew the detector plane at `-sdd` from the isocenter, the projector places it at `-(sdd - sid)` (SDD is measured from the source, not from the rotation axis — see `backend.parallelproj.geometry`). The drawn plane was `sid` mm too far out, the central rays were longer than the real rays (`sdd`).
- **Implementation:**
  1. `create_volume_figure(..., origin=None)`: `origin` = the world position `(x, y, z)` of the first voxel (DICOM origin, same convention as `Volume.origin`). The mesh (iso mode) and the voxel cloud (volume mode) are drawn at the real first-voxel location; the camera bounds frame the cell-centered grid (extent `n * spacing`). `None` retains the old schematic centering (backward compatibility).
  2. Downsampling correctness: mean-pooling `factor` voxels shifts the first drawn voxel center by `0.5 * (factor - 1)` source voxels into the origin; the drawing paths (iso: total factor `downsample`; volume: `downsample * ds`) apply the shift so the plane lies exactly on the world positions that the projector traces through. The legacy path (`origin=None`) is unchanged.
  3. `get_volume_center(..., origin=None)`: with origin, the real grid center (`origin + half the extent`), without `(0, 0, 0)`.
  4. `get_detector_position()`: detector plane at `did = sdd - sid` from the isocenter — same convention as `backend.parallelproj.geometry`; central rays now with real length `sdd`.
  5. `app.py` passes `volume.origin` to `create_volume_figure()` and `get_volume_center()`; volumes without an `origin` attribute fall back to the legacy centering.
- **Files:** `src/visualization/volume3d.py`, `src/visualization/app.py`, `tests/unit/test_volume3d.py` (new, 5 tests), `tests/unit/test_geometry_trajectory.py`, `docs/geometry.md`, `docs/superpowers/specs/2026-11-12-3d-view-real-world-origin-design.md` (new)
- **Depends on:** T-55, T-93 (reported error)
- **Acceptance:** The iso mesh and voxel cloud lie at `origin + index * spacing` (tested exactly, also after downsampling at the merged voxel centers); legacy `origin=None` placement unchanged; detector plane at `sdd - sid` from the isocenter. Demo volume (origin (0,0,0)): the 3D view shows the head in the `+` octant — exactly like the simulated FP (phantom at the top of the detector); dummy measurement (centered): 3D view centered — matching its FP. Full suite green, 0 skips.
- **Known limit (update Nov 13, 2026):** The helical feed is now implemented (`b7b7279` — z-feed per projection, `z_step = pitch * n_rows * row_spacing / ppr`); the projector applies `pitch` as table feed. Verification tests and doc sync: ✅ T-104 (Nov 17, 2026).
- **Status:** ✅ Done (Nov 12, 2026) — 5 new tests in `test_volume3d.py` (exact mesh/marker positions, legacy path, downsampling), `test_get_detector_position` switched to the `sdd - sid` convention. Known: for the demo volume the FP shows the phantom head at the top of the detector — this is now **intentionally visible** (the view shows what is computed); whether to center the demo phantom on the rotation axis is a separate decision → T-95.

### `[x]` T-95 — Demo phantom origin centered on the rotation axis
- **Goal:** `create_shepp_logan_hu()` created the demo phantom with origin (0,0,0) — the head sat in the `+x/+y/+z` octant, outside the in-plane FOV and half outside the cone (the quirk that T-93 had only worked around for the dummy copy). Now centered: the first voxel sits at minus half the voxel-center extent per axis (DICOM order x, y, z), the grid center on the rotation axis.
- **Files:** `src/visualization/phantom.py`, `tests/test_phantom.py`
- **Depends on:** T-94
- **Implementation:** Origin computed in `create_shepp_logan_hu()` instead of (0,0,0); the thereby redundant `_centered_shepp_logan_hu` wrapper in the dummy generator removed — the dummy now uses the shared default volume function directly. The ideal-FP disk cache remains valid: the world position of the centered volume is identical to the previous dummy copy (same array, same spacing, same origin).
- **Acceptance:** A regression test pins the grid center ≈ (0,0,0) in all axes; `test_hu_volume_metadata` pins the centered origin; FP and 3D view agree (phantom centered on the rotation axis, central ray through the center of the head).
- **Status:** ✅ Done (Nov 12, 2026) — 1 new regression test, metadata test updated; 65 tests of the affected modules green.

### `[x]` T-96 — Dummy measurement generated automatically with the demo image
- **Goal:** Loading the demo image ("Load Demo Phantom" in the empty state) automatically creates the coherent demo trio — volume + dummy geometry + synthetic measurement — without a separate button click (user decision: "generate automatically when demo image is loaded").
- **Files:** `src/visualization/sidebar.py` (`load_demo_volume`), `src/visualization/app.py` (spinner text), `tests/unit/test_demo_load.py` (new, 2 tests)
- **Depends on:** T-93, T-95
- **Implementation:** `load_demo_volume()` calls `create_dummy_measured_sinogram()` and sets the trio in the session state (volume, dummy geometry with `geometry_is_default=False`, sinogram, sample selection to "all", `clear_geometry_edit_state`). The manual "🎲 Generate dummy measurement" button remains for explicit regeneration. The ideal FP is disk-cached → ~3.5 s after the first generation (~13–23 s fresh), the spinner in the empty state names the measurement steps.
- **Acceptance:** AppTest (generator stubbed, numerics in `test_dummy_measurement.py`): clicking "Load Demo Phantom" sets the coherent trio (sinogram format `"synthetic"`, dummy geometry, "all" preset) and overwrites previously loaded data.
- **Status:** ✅ Done (Nov 12, 2026) — 2 new tests in `tests/unit/test_demo_load.py` (own module with module-scoped `AppTest`, fresh session → empty state).

### `[x]` T-97 — Sinogram views in the correct detector spacing
- **Goal:** The projection views in the sinogram inspection tab (measured, simulated, difference) showed the raw array without accounting for pixel anisotropy in mm — a 2 mm × 1 mm detector showed the phantom half as tall as reality. Now the UI resamples the row axis by row/col spacing before display — the same edge conversion the MPR planes get (`to_isotropic`).
- **Files:** `src/visualization/projection_panel.py` (`projection_display_spacing`, `_render_projection_image`, difference view), `tests/unit/test_projection_panel.py` (2 tests)
- **Depends on:** T-93
- **Implementation:** New helper `projection_display_spacing(geometry)` → `(det_row_spacing_mm, det_col_spacing_mm)` or `None`; `_render_projection_image(..., spacing=)` and the difference view apply `to_isotropic` (lazily from `visualization.app`) to the normalized image. Without geometry (unknown spacing) the raw shape remains unchanged.
- **Acceptance:** Helper tests pin `(2.0, 1.0)` for the dummy geometry or `None` respectively; the views show square mm pixels; existing inspection tests remain green.
- **Status:** ✅ Done (Nov 12, 2026) — 2 new helper tests, `test_sinogram_inspection_*` suite green.

### `[x]` T-99 — Geometry loading in the Geometry tab instead of the sidebar; trajectory settings visualization only
- **Goal:** The geometry file upload (including the notes "Geometry loaded!"/"No geometry file loaded") lived in the sidebar expander — the note about the loaded geometry belongs next to the readouts and the edit form in the Geometry tab. The sidebar now holds only the trajectory overlay settings ("Projections", "Trajectory Downsample") — visualization only, without influence on the forward projection (which uses the sample options in the sinogram inspection tab).
- **Files:** `src/visualization/projection_panel.py` (`render_geometry_tab`: uploader + load logic + notes), `src/visualization/sidebar.py` (`_render_geometry_section` without upload; caption "3D geometry overlay only"; dead imports removed)
- **Depends on:** T-93, T-98
- **Implementation:** Uploader + upload dedup (`last_loaded_geometry_key`) + temp file path move into `render_geometry_tab`; after a successful load, `st.rerun()` (the readouts/form above rendered the old geometry in the same run). The sidebar section keeps "Projections"/"Trajectory Downsample" with the caption "3D geometry overlay only — does not affect the forward projection. Load a geometry file in the Geometry tab." — both widgets feed only `get_trajectory_positions`/`add_trajectory_to_figure` (3D overlay), never the FP.
- **Acceptance:** UI smoke suite green (sidebar expander "Projection Geometry" remains, now without upload); notes appear in the Geometry tab; trajectory settings affect only the 3D overlay.
- **Status:** ✅ Done (Nov 12, 2026) — `test_ui_smoke.py` + `test_demo_load.py` green, flake8/black/isort clean.

### `[x]` T-100 — Difference image starts at the same height as the neighboring columns
- **Goal:** The difference image in the sinogram inspection tab started one caption line higher than the measured/simulated images: the neighboring columns have `st.caption` above the image, the difference column passed its label as an `st.image` caption (below the image) — so the image began at the top of the column. Now the same structure in all three columns: caption line at the top, then the image.
- **Files:** `src/visualization/projection_panel.py` (difference branch)
- **Depends on:** T-97
- **Implementation:** `st.caption("Difference (measured − simulated)")` above the image, `st.image` without a `caption=` parameter — the three columns are structurally identical and the image top edges are aligned.
- **Acceptance:** Difference image starts at the same vertical height as measured/simulated; UI smoke suite green.
- **Status:** ✅ Done (Nov 12, 2026) — `test_ui_smoke.py` + `test_projection_panel.py` green, lint clean.

### `[x]` T-101 — Shepp-Logan phantom rotated 90°: first (anterior) projection shows the classic upright oval
- **Goal:** The 3D phantom placed the classic Shepp-Logan disk in the axial plane (classic-horizontal → x, classic-vertical → y). The first projection (source at 0° = anterior, +X; detector columns along y, rows along z) therefore showed the phantom rotated by 90° (tumors on the left, "top ellipse" on the right). Now: the classic disk lies in the coronal plane — classic-horizontal → y (patient left-right), classic-vertical → z, depth axis → x (anterior-posterior). The first projection shows the upright oval (skull 138 mm wide × 184 mm high), the head dimensions are anatomically plausible (A-P 180 mm > L-R 138 mm, S-I 184 mm).
- **Files:** `src/visualization/phantom.py` (`ELLIPSOIDS_3D` cyclically permuted: (x0, y0, z0) → (z0, x0, y0), a/b/c follow; `create_shepp_logan_3d` builds the classic plane from rows (y) and slices (z), depth axis = columns (x); `DUMMY_CACHE_VERSION` 2 → 3, 2D docstring), `src/visualization/volume3d.py` (`get_camera_preset` + PyVista `camera_views`: front = +X anterior, back = −X, left = +Y, right = −Y), `src/visualization/mpr.py` (plane comments switched to the patient convention), `docs/geometry.md` (coordinate-system section: X = anterior/posterior, Y = lateral — was inconsistent with the angle diagram and the code), `tests/test_phantom.py` (head dimensions test updated to the new axis assignment)
- **Depends on:** T-93, T-95
- **Implementation:**
  1. `ELLIPSOIDS_3D`: cyclic permutation of the positions (x0, y0, z0) → (z0, x0, y0) with a along y, b along z, c along x; theta now rotates in the classic (y, z) plane, the ±18° chamber tilts are preserved. Comments switched to y sign labels (+y = patient left).
  2. `create_shepp_logan_3d`: the (V, U) grid runs over slices (z) × rows (y), the ellipse formula rotates in this plane, the fill loop runs over the columns (x). Shape (num_slices, size, size) and spacing contracts unchanged.
  3. `DUMMY_CACHE_VERSION` bumped — the ideal-FP cache does not include the phantom orientation in its fingerprint and would otherwise reuse a stale (unrotated) projection.
  4. Camera presets: "front" now looks from +X (anterior, like the FP at 0°), "left" from +Y — previously the names followed the obsolete X=lateral convention and were wrong relative to the FP direction.
- **Acceptance:** The first (anterior) projection shows the upright oval (before: nearly round blob with lateral tumors — before/after verified as PNG); head dimensions x≈180/y≈138/z≈184 mm; full suite 340 passed, 0 skipped; flake8/black/isort clean.
- **Status:** ✅ Done (Nov 12, 2026) — `DUMMY_FP_CACHE` is automatically invalidated by the version bump; the first demo run recomputes the FP.

### `[x]` T-103 — Restore last session button in empty state (survive reload)
- **Goal:** After a browser reload (new Streamlit session), volume, geometry, and demo state are gone from `session_state`, although the caches (`data/.last_loaded.json`, in-memory `_volume_cache`, disk-cached ideal FP) survive. The empty state now gets a "↺ Restore last session" button that restores the last state: DICOM volume from the in-memory cache (reload = same server process → cache hit), demo trio rebuilt from the disk-cached forward projection.
- **Files:** `src/visualization/volume_cache.py` (record `{kind, files}`; `save_last_demo`, `load_last_session`; `load_last_loaded` compatibility), `src/visualization/sidebar.py` (`load_demo_volume` persists the demo, `restore_last_session`), `src/visualization/app.py` (restore button in `render_empty_state`)
- **Depends on:** T-85, T-96
- **Status:** ✅ Done (Nov 12, 2026) — restore button appears only when a valid session record exists; Clear Cache removes it (cache file deleted).

### `[x]` T-109 — Action queue: new clicks do not stop running actions
- **Goal:** The four long-running UI actions (Load Series, Load Measurements, Dummy measurement, Run Forward Projection) are executed per session in a FIFO queue. Another click does not stop a running action and does not discard a finished result. The queue is accessible via the sidebar checkbox "Show queue" (off by default, without an additional expander), shows waiting entries, and allows canceling individual waiting entries.
- **Files:** `src/visualization/action_queue.py` (Streamlit-free registry with one daemon worker per session), `src/visualization/actions.py` (freeze inputs, apply results on the main thread, queue panel and poller), `src/visualization/sidebar.py`, `src/visualization/projection_panel.py`, `src/visualization/app.py`, `tests/unit/test_action_queue.py`, `tests/unit/test_actions.py`, `tests/integration/test_ui_smoke.py`, `docs/actions.md`
- **Depends on:** T-85, T-108
- **Implementation:** Every button click freezes its inputs in a `run()` closure and appends the entry to the session queue. One worker per session works strictly FIFO, one entry at a time; `drain_action_results` applies finished entries at the start of `main()`, before widgets are created. An invisible 1-second poller forces an app rerun on status changes — even when "Show queue" is off. Canceling is only possible for waiting entries (a running C call cannot be stopped). A 10-minute timeout marks hanging entries as failed. `actions_inline` is a pure test seam for AppTest.
- **Acceptance:** No action blocks the script thread; entries run in click order; finished results are not lost through a rerun; the panel lists status, runtime, progress, and errors and offers "✕ Cancel" only for waiting entries; suite green with no skips, lint clean.
- **Status:** ✅ Done (Nov 19, 2026) — 14 queue and 12 action unit tests; queue panel, `Show queue`, and cancel of a waiting entry covered in the UI smoke. Test bar 359 → 387 passed, 0 skipped; flake8/black/isort clean. Verified in the browser (port 8502): panel in the sidebar, live progress (`60/60`), result even with the panel hidden, click responsiveness during the run, cancel of a waiting entry, tab switching without errors, new tab without a queue. `AppTest` does not fire `run_every`. Open due to the environment: real DICOM/projection files and a CUDA device (here `CUDA present: False`; `use_cuda=True/False` yield identical sums, the worker run with the CUDA option ends normally). Details in `docs/actions.md` and in the plan.

### `[x]` T-110 — Scan projection count in the Geometry tab, overlay display in the 3D options
- **Goal:** The two trajectory overlay widgets from the sidebar expander "Projection Geometry" are in their thematic place: the scan's projection count in the Geometry tab next to the readouts, visibility ("Show projections") and "Trajectory Downsample" (pure 3D display) in the 3D options popover of the viewer tab. The in-canvas "Projection Geometry" on/off buttons are gone: a single switch instead of two control locations. The number is the **scan length** (not one rotation): it controls both the 3D trajectory and the projection axis of the forward projection; `projections_per_rotation` only says how many views one rotation has.
- **Files:** `src/visualization/projection_panel.py` (`render_geometry_tab`: projection count; `scan_n_projections` helper; FP axis and `n_projections_total`; `clear_geometry_edit_state` discards them), `src/visualization/sidebar.py` (`_render_geometry_section` removed, default geometry remains via `_ensure_geometry`), `src/visualization/app.py` (viewer popover, `show_projections` gate, count via helper), `src/visualization/volume3d.py` (`add_geometry_toggle` removed), `tests/unit/test_geometry_toggle.py` (deleted), `tests/integration/test_ui_smoke.py`
- **Depends on:** T-99
- **Implementation:** `scan_n_projections(geometry)` reads `st.session_state["scan_n_projections"]` (fallback `projections_per_rotation` until the Geometry tab has rendered once — Streamlit applies widget values before the script run). The viewer draws the trajectory from it, the FP resolves its projection selection against `(n_scan, rows, cols)` and passes `n_projections_total=n_scan` so that a helix stays centered over the whole scan. Loading or generating a geometry discards the key so that the new geometry dictates its value. The sidebar now only holds the default geometry fallback.
- **Acceptance:** Sidebar shows only Image/Measurements; the Geometry tab has exactly one "Projections" field (initial value = `projections_per_rotation`); "all" in the sample options projects `n_scan` projections (not `projections_per_rotation`); the 3D options offer "Show projections" (on) and "Trajectory Downsample" (1/100); the Plotly spec no longer carries `updatemenus`; suite green with no skips, lint clean.
- **Status:** ✅ Done (Nov 19, 2026) — toggle module deleted, UI smoke adapted; test bar 359 passed / 0 skipped. Verified in the browser (port 8502): "Projections" = 12 ⇒ 3D trajectory with 12 points **and** FP run reports `Forward projecting 0/12` / `Simulated: (12, 192, 512) · 12 projections` (with `projections_per_rotation` = 60 it would have been 60).

### `[x]` T-11-01 — Row sinogram as a second view row
- **Goal:** The sinogram inspection tab shows a second view row below the projection slider in the `row → col → projection` scheme: for a selected detector row, columns against projection angles, as measured / simulated / difference side by side, with its own row slider.
- **Background:** The first row only showed the projection view (`row × col` at a fixed projection index). This made it impossible to see the sinogram character of the data — how a detector row evolves across the projections.
- **Files:** `src/visualization/projection_panel.py` (`row_sinogram` helper, second row in `render_comparison_tab`, shared level/window, `render_forward_projection_tab`), `src/visualization/app.py` (new tab), `src/visualization/sidebar.py` (note), `tests/unit/test_projection_panel.py`, `tests/integration/test_ui_smoke.py`, `AGENTS.md`
- **Depends on:** T-68, T-97
- **Implementation:**
  1. `row_sinogram(array, row_index)` slices a row from the canonical stack `(proj, row, col)` and transposes it to `(col, proj)` — detector columns vertical, projection angles horizontal.
  2. The new row sits directly below the projection slider and mirrors the first: three panels with captions and placeholders; `sino_row_index` is clamped like the projection index via `resolve_view_index` and gets its own slider below the row. Missing simulated data clamps the index to the respective available row count.
  3. No detector-spacing resampling for the sinogram images: the horizontal axis is an angle index, not a detector column. The difference appears only when the shapes match (same rule as in the first row).
  4. Both rows use the same viewer: the box height is capped at the longest side of a projection frame (`comparison_view_height`, 360–720 px), the image scrolls inside the box, `Ctrl` + mouse wheel zooms (0.1×–8×) around the cursor, and double-click resets. The box height applies to both rows so they are flush; the projection is vertically centered as long as it fits in the box. The iframe viewer (`build_zoomable_image_html`) gets a dark scrollbar theme (`color-scheme: dark`) because it does not inherit the app theme. PNG as a data URI (long side ≤ 2048 px) so the payload stays small even at full projection count.
- **Acceptance:** A loaded measurement shows "Measured sinogram, row n/N" and a "Row index" slider; with a matching simulation, the simulated sinogram and the difference fill in; empty slots reserve the same height as in the first row; no exception without a volume, without a measurement, or with shape mismatches. Both rows are capped at the same height, scroll internally, and zoom via `Ctrl` + mouse wheel. Suite green, 0 skips, lint clean.
- **Status:** ✅ Done (Nov 19, 2026) — 2 helper tests (axes/row) and 2 UI smoke tests (row with slider, difference); placeholder test updated to 6 empty slots. Suite 394 passed, 0 skipped (with Git Bash on `PATH`), flake8/black/isort clean. Verified in the browser (port 8502): dummy measurement and FP fill both rows; "Projection index" sits above, "Row index" below the sinogram row; empty and difference placeholders appear as expected, no console errors. **Follow-up (Nov 19, 2026):** at a column width of ~2500 px the second row was tall and made the page unusably long. Fixed with the capped, scrollable, zoomable viewer for **both** rows (7 new tests: height cap, PNG data URI incl. downscale, viewer HTML incl. dark scrollbar); test bar 398 → 405. Verified in the browser (port 8506): both iframes 300 × 512 px, projection vertically centered (144 px top/bottom), sinogram scrolls (scrollHeight 2471), `Ctrl` + mouse wheel zooms in both rows (115 % → 345 px wide), double-click resets to 100 %, `color-scheme: dark` active, no console errors. **Follow-up 2 (Nov 19, 2026):** all views and slices now use a shared level/window (`stack_window` over the measured + simulated stack, `window_image` with clipping) and a shared symmetric difference scale (`difference_scale`, chunk-wise, 0 stays mid-gray); the statistics are cached in `st.session_state` per stack so sliders do not re-read hundreds of MB at full geometry. The sample options including the run button moved to their own tab "🚀 Forward Projection" between Geometry and Sinogram Inspection (`render_forward_projection_tab`); the sinogram tab is now a pure image grid. The names of the two index sliders are only present for screen readers. 6 new helper/cache tests, suite **411 passed, 0 skipped**, flake8/black/isort clean; verified in the browser (port 8506): tab order, FP controls, hidden slider names, and all six grayscale images without exception. **Follow-up 3 (Dec 01, 2026):** the row sinogram starts at the centre detector row (`n_rows // 2`) instead of row 0 — the edge row mostly shows the detector border. `resolve_view_index`, `clamp_index_state`, and `index_slider` take a `default` used only when the key is absent; the projection index keeps 0. **Follow-up 4 (Dec 01, 2026):** a stored index that is out of range for the *current* stack now falls back to the default instead of being clamped to the nearest bound — a 192-row centre (96) on the 64-row Kugelwald stack used to land on the last row (63) and read as "the default is ignored"; it now shows the new centre. Both rows also label their image axes in the viewer ("cols"/"rows" for the projection frame, "proj"/"cols" for the row sinogram); the labels live outside the scroll box, so they stay put while the image is scrolled or zoomed. Verified in the browser (port 8501): Shepp-Logan row 97/192, Kugelwald after the switch row 33/64, `xlabel`/`ylabel` per iframe (`cols`/`rows` first row, `proj`/`cols` second).

### `[x]` T-11-02 — 3D trajectory points vectorized (queue request measured and rejected)
- **Goal:** The point calculation for the 3D overlay (`get_trajectory_positions`) is fast enough that a geometry change does not need to put it into the action queue — measured, evidenced, and the need thereby corrected.
- **Background:** User request: "also put the geometry calculation into the queue when the geometry changes". The measurement disproves the premise: `get_trajectory_positions` cost 12.5 ms at the default 2304 projections (302 ms at 51k) — the queue (worker thread, toast, 1-Hz rerun poller) would have cost more per job than the calculation itself. The visible freeze after a geometry change comes from trace construction (`add_trajectory_to_figure`, 4.8 s at downsample 1/1 due to ~2300 traces) and the isosurface (~0.5 s, `create_volume_figure`), which remain on the script thread as a UI render path.
- **Files:** `src/visualization/volume3d.py` (`get_trajectory_positions` vectorized with numpy), `tests/unit/test_geometry_trajectory.py` (+1 regression test), `AGENTS.md`, `docs/plan.md`
- **Depends on:** T-104
- **Implementation:** Angles and z-feed are evaluated as numpy arrays (`linspace(endpoint=False)` for `i/n · total_angle`, `arange(n) · z_step` for the centered helical feed) and converted via `zip(...tolist())` into the previous contract form (a list of `(x, y, z)` tuples) — tuple creation was the remaining cost driver after vectorization. A regression test pins the vectorized output to the scalar `get_source_position`/`get_detector_position` formulas (helix, all offsets, rel 1e-9).
- **Acceptance:** Vectorized output == scalar formulas; 2304 projections ≤ 5 ms, 51k ≤ 100 ms (before 12.5 / 302 ms); suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — 12.5 → 2.6 ms (2304) and 302 → 57 ms (51k); suite 412 passed / 0 skipped, flake8/black/isort clean. Open follow-up costs deliberately left untouched: detector-plane traces (up to ~0.5 s at downsample 1/10) and uncached `create_volume_figure` (~0.5 s per rerun) — candidates for a separate task.

### `[x]` T-11-03 — Comparison views square by default
- **Goal:** All slots in the sinogram inspection tab (both rows) are square by default: height = rendered column width via CSS `aspect-ratio`, independent of window width. The Python heights (`comparison_view_height`, `PLACEHOLDER_HEIGHT_PX`) become the fallback.
- **Background:** User request: "make first row measured sinogram window square as default". Previously the boxes measured 300 × 512 px (height = largest frame side, capped 360–720 px) — a tall window with large empty margins in which the measured sinogram (~35 px image height) got lost, vertically centered.
- **Files:** `src/visualization/projection_panel.py` (`SQUARE_VIEW_CSS`, injection in `render_comparison_tab`, `_render_placeholder` as a `.sino-placeholder` div, doc for `comparison_view_height`), `tests/integration/test_ui_smoke.py` (`_main_text` reads markdown, placeholder test counts 6 square slots + stylesheet, dead `_block_heights` helper removed, `test_comparison_tab_lists_missing_inputs` reads markdown), `AGENTS.md`, `docs/plan.md`
- **Depends on:** T-11-01
- **Implementation:**
  1. `SQUARE_VIEW_CSS`: `iframe.stIFrame, iframe[title="st.iframe"] { height: auto !important; aspect-ratio: 1 / 1 !important; }` — both selector pairs target the same iframes so that the Streamlit pin range (1.37–1.39) is covered; `.sino-placeholder` as a flex-centered, dashed square div. The demo banner and the `st.info` boxes in the Geometry tab are not affected by the selector (deliberately no `:has(stAlert)`).
  2. `_render_placeholder` renders the note as a `.sino-placeholder` div instead of `st.container(height=...)` + `st.info` — the slot itself is square and reserves exactly the footprint of a filled view. The text therefore moves from `at.info` to `at.markdown`, which is why the smoke tests read markdown as well.
  3. Alternatives discarded: `streamlit:setFrameHeight` self-resize from the iframe (in the live test the Streamlit parent node does not respect the message for `components.html` — no resize) and server-side column-width estimation (unknown in the backend).
- **Acceptance:** All six slots square at any window width; both rows flush; placeholder texts still visible in the smoke tests; suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — verified in the browser (port 8501): filled views 190 × 190 px, empty slots 188 × 188 px (before 300 × 512); suite 412 passed / 0 skipped, flake8/black/isort clean.

### `[x]` T-11-04 — FP start blocked when parallelproj is missing
- **Goal:** A click on "Run Forward Projection" without parallelproj installed starts nothing: an `st.error` explains the cause and the env fix instead of silently putting zeros into the queue. The passive `st.warning` above the button remains.
- **Background:** User request: "Print warning before trying to start projection if parallelproj not available". After a start via an interpreter without parallelproj (e.g. system Python 3.13 with Streamlit but without parallelproj — PyCache evidence from the same day) the placeholder backend returned zeros; the warning in the tab was overlooked.
- **Files:** `src/visualization/projection_panel.py` (`render_forward_projection_tab`, click guard), `tests/integration/test_ui_smoke.py` (+1 test), `AGENTS.md`, `docs/plan.md`
- **Depends on:** T-110
- **Acceptance:** Without parallelproj the click shows an error and enqueues nothing (`forward_projection` stays empty); with parallelproj the button behaves unchanged; CI (with parallelproj installed) stays green; suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — guard checks `PARALLELPROJ_AVAILABLE` before enqueueing; the test monkeypatches the flag and checks the error message plus the empty result. UI smoke module 36 passed; test bar 412 → 413.

### `[x]` T-11-05 — Demo measurement without scatter (alignment check)
- **Goal:** The dummy measurement is generated without scatter (`spr=0.0`, Poisson noise remains) so that measured and simulated projections can be compared for geometric congruence in the sinogram inspection tab.
- **Background:** User impression: "dummy measurement and FP look geometrically shifted". Number check against the FP cache: best integer shift (0, 0) px — no real shift; row flip ruled out (NCC unflipped 0.99691 vs. flipped 0.99415). The scatter (spr 0.3, σ 25 mm at the detector) explains the impression: NCC falls 0.99998 → 0.99691, MAE rises 0.0053 → 0.3089. Scatter is therefore switched off for now; the generator default (0.3) and the scatter tests in `tests/test_dummy_measurement.py` remain untouched.
- **Files:** `src/visualization/sidebar.py` (`load_demo_volume` calls the generator with `spr=0.0`), `tests/unit/test_demo_load.py` + `tests/integration/test_ui_smoke.py` (stub takes `**kwargs`, params spr 0.0), `docs/plan.md`
- **Depends on:** T-93
- **Implementation:** `load_demo_volume` calls the generator with `spr=0.0`. **Follow-up (browser verification):** the sidebar button "🎲 Generate dummy measurement" runs through a second path (`actions.enqueue_dummy_measurement`) that called the generator with defaults (`spr=0.3`) — that is why the first verification still showed the scatter metric (MAE 0.3242). This path now also calls with `spr=0.0`; the generator default remains for direct callers.
- **Acceptance:** The demo measurement corresponds to exp(−ideal) + Poisson noise; measured vs. simulated at the same energy at noise level (MAE ≈ 0.005); shift/flip ruled out; suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — verified in the browser (port 8520, sidebar button + "Run Forward Projection"): **MAE 0.005668 · RMSE 0.008881 · SSIM 0.9950** (before 0.3242 / 0.4251 with scatter) — panels congruent at noise level. Headless check: best shift (0, 0), NCC 0.99998; FP cache freshly computed and replaced (max diff to the old cache 0.0). Demo/smoke tests 19 + 36 passed; suite 413 / 0 skipped; lint clean.

### `[x]` T-11-06 — Light demo scatter back on (shared constants)
- **Goal:** After the alignment check (T-11-05), scatter returns in a "light" form: `spr=0.05`, `scatter_sigma_mm=10 mm` (before 0.3 / 25 mm — the halo that looked like misalignment), as shared constants for both demo entry points.
- **Background:** User request: "re-include lighter scatter". The misalignment impression came from the wide 25-mm blur at spr 0.3; light scatter preserves realism (contrast loss) without the halo. During implementation it turned out that the sidebar button "🎲 Generate dummy measurement" had a **second** generator call via `enqueue_dummy_measurement` with defaults (which is why the first browser verification for T-11-05 still showed MAE 0.3242) — both paths now use the same constants.
- **Files:** `src/visualization/phantom.py` (`DEMO_SPR`, `DEMO_SCATTER_SIGMA_MM`), `src/visualization/sidebar.py`, `src/visualization/actions.py`, `tests/unit/test_demo_load.py` + `tests/integration/test_ui_smoke.py` (stub params), `docs/plan.md`
- **Depends on:** T-11-05
- **Acceptance:** Both demo paths generate identical measurements with spr 0.05 / σ 10 mm; expected app metric MAE ≈ 0.05 (between noise-free 0.0057 and old 0.32); suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — headless check against the FP cache: stack MAE 0.05124, frame 1: 0.05211 (max 0.161). Tool note: a suite run with `%PATH%` expansion before conda activation ran in system Python 3.13 (9 skips, 2 false failures) — invalid; the corrected run (delayed expansion after activation) is authoritative.

### `[x]` T-11-07 — Queue window always visible (dark gray, scrolling)
- **Goal:** The queue panel is visible without a switch: the "Show queue" checkbox is removed, and the window shows by default as a dark gray, scrolling box at the bottom of the sidebar. The running entry is always at the very top of the window (below it waiting entries, then the finished history).
- **Background:** User requests: "show the queue per default in dark gray window in sidebar", "remove the checkbox", and "always show (last) running process". The window grows up to 200 px and then scrolls internally instead of stretching the sidebar; the box opening is scrolled to the top, so the running entry is sorted to the beginning — the history slides below the fold.
- **Files:** `src/visualization/actions.py` (`QUEUE_PANEL_CSS`, container with a fixed height, order running → waiting → finished), `tests/integration/test_ui_smoke.py`, `docs/actions.md`, `docs/plan.md`
- **Depends on:** T-109
- **Acceptance:** No more "Show queue" checkbox; queue window always rendered; the CSS only targets the queue window, not the sidebar base block (same test id — scope via `[height]`); running entry rendered before finished ones; suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — verified in the browser (port 8513, dark theme): sidebar otherwise normal, queue window dark gray (`#383b44`) with light text, no checkbox. The first CSS version hit the sidebar base block and colored the whole sidebar — scope extended with `[height]` (only the queue window has a fixed height). Suite 414 / 0 skipped; lint clean (black only formatted the new test). Tool note: `set PATH=…%PATH%` on the same `cmd` line as the activation expands `%PATH%` **before** activation and destroys the env — the run happened in system Python (9 skips, 2 false failures, invalid); authoritative is the run with a batch file (set PATH before activation).

### `[x]` T-11-08 — Level/window options in the sinogram inspection tab
- **Goal:** A "🎚️ Level / Window" expander above the comparison views (collapsed by default): level and window width as percentages of the auto stack window; level 50 / width 100 reproduces the auto window exactly.
- **Background:** User request: "include sinogram level window options (collapsed by default above)". The tab shows detector values, not HU — hence percentage sliders instead of the viewer tab's HU presets; fixed 0..100 bounds so a new dataset can never leave a saved slider value out of range. The running entry continues to be driven by the shared window (`cached_comparison_scales`); the sliders map only a subrange of it.
- **Files:** `src/visualization/projection_panel.py` (`relative_window`, `render_level_window_options`, call in `render_comparison_tab`), `tests/unit/test_projection_panel.py`, `tests/integration/test_ui_smoke.py`, `docs/plan.md`
- **Depends on:** T-11-01
- **Acceptance:** Expander collapsed above the views; defaults change nothing (auto window); smaller width zooms into a subrange; slider values survive dataset changes without exception; suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — 3 unit tests (`relative_window`: identity, subrange incl. edge behavior, minimum width against zero span) + 1 smoke test (expander collapsed above the views, slider defaults 50/100). Suite 418 / 0 skipped; lint clean. **Follow-up (Dec 01, 2026):** the difference images get their own level/window instead of sharing the projection window. A difference is a signed error map with zero at mid-gray, so it needs its own symmetric scale: a narrower projection window would either wash the errors out or clip them to black. Two more sliders ("Difference level", "Difference width", defaults 50/100) map onto the auto difference range via `relative_window((-scale, scale), …)`; 50/100 reproduces the old auto behaviour exactly. `render_level_window_options` now returns `(window, diff_window)` and `difference_image(delta, window)` takes the window it is drawn with. 1 unit test (`test_difference_image_uses_its_own_window`) plus the smoke test extended with both sliders.

### `[x]` T-11-09 — Single-voxel geometry test (DICOM roundtrip + detector centering)
- **Goal:** A test writes a 64³ DICOM series with exactly one dense voxel at the image center, loads it via the app loader, projects with the default geometry, and checks that the voxel hits the detector center at every gantry angle; artifacts (series, raw projections, comparison PNG) are under `C:\Users\hellwege\CTBeamStudio_Data\SingleVoxel`.
- **Background:** User request: "test for single voxel in image center, save as dicom and load into app, projection with default geometry and visualize diffs". A centered single voxel is the sharpest geometry probe: row/column flips, z offsets, or detector offsets show up immediately as pixel deviations of the centroid. The analytical expectation accounts for the scan-plane offset (`z_center = −0.5 mm` for an even number of slices): expected centroid row = (voxel_z − z_center) · sdd/sid + n_rows/2 − 0.5.
- **Files:** `tests/unit/test_single_voxel_projection.py` (new: 2 tests + artifact writer), `AGENTS.md`, `docs/plan.md`
- **Depends on:** T-110
- **Acceptance:** The DICOM roundtrip lands the voxel exactly on the world origin axis; all 8 angles (45° steps) non-empty; centroid deviation ≤ 1 px on both axes; artifacts best-effort under `CTBeamStudio_Data\SingleVoxel` (series app-loadable, `projections.npy`, PNG); suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — roundtrip exact (voxel at (0,0,0)); measured centroids (32.500 / 255.500) in all 8 angles — deviation ≤ 0.001 px; max values 0.016–0.020 (line integral of a 1-mm HU-500 voxel ≈ 0.029 — the first threshold of 0.1 was too tight and wrongly flagged as an "empty projection"). **Follow-up (user request "store geometry file"):** the test now also writes `geometry_default.yaml` (the exact projected `ProjectionGeometry()` config) into the same artifact folder — verified via a `load_geometry` roundtrip (sdd 1000 / sid 500 / 64×512 / flat / 2304 / pitch 0), so the app does not auto-restore the last-used (AAPM) geometry. **Follow-up 2 ("redo without scatter or noise"):** the artifacts now include `measured_sinogram.npy` (8×64×512, canonical, app-loadable via `load_sinogram`); verified via the real app loaders: load DICOM → FP → **bit-identical** (MAE 0, max 0) — the measurement/simulation pair is exactly reproducible without scatter or noise. Artifacts under `CTBeamStudio_Data\SingleVoxel` (64 slices, `geometry_default.yaml`, `projections.npy`, `measured_sinogram.npy`, `projections_meta.json`, PNG). Test bar 418 → 420; lint clean.

### `[x]` T-11-10 — "Kugelwald" geometry test (9 spheres, off-axis + full cone z range)
- **Goal:** Like T-11-09, but with 9 spheres (1 on the rotation axis, 8 on a 20-mm ring, z alternating ±12 mm): the detector mapping test now covers off-axis columns and the full z range of the 64-row cone; each sphere has an analytical pinhole expectation and must be hit within ≤ 1 px in all 8 angles.
- **Background:** User request: "same kind of test with Kugelwald phantom". A centered single voxel sees no off-axis errors; a Kugelwald does. The ring angles are offset by 22.5° from the 45° viewing directions so that no two spheres lie on one line of sight (with aligned grids the blobs merge — the first version with a 3×3×3 grid failed exactly because of this: the three x-spheres project to almost the same detector point in the viewing direction, and a centroid deviation of up to 1.67 px is then blob overlap, not a geometry error).
- **Files:** `tests/unit/test_kugelwald_projection.py` (new: 2 tests + artifact writer), `AGENTS.md`, `docs/plan.md`
- **Depends on:** T-11-09
- **Acceptance:** The DICOM roundtrip places all 9 spheres at their planned voxel centers (HU 1000); no two expected projections closer than 8 px (self-check per view); local centroids (±10-px window, since the ~10-px blobs would otherwise be asymmetrically clipped) ≤ 1 px; artifacts best-effort under `CTBeamStudio_Data\Kugelwald` (series, `geometry_default.yaml`, `projections.npy`, `projections_meta.json`, PNG); suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — 2 tests green; all 9 spheres within ≤ 1 px in all 8 angles (worst across both axes confirmed in the test); artifacts under `CTBeamStudio_Data\Kugelwald`. Test bar 420 → 422; lint clean. **Follow-up (user request "spheres identifiable by distances to center, make unique each"):** sphere layout revised — 4 radius pairs (10/12/16/18/22/24/26/28 mm, diametrically mirrored, z split ±8 mm) + axis sphere; all 3D distances to the center are **unique** (min gap 1.4 mm, pinned in the roundtrip test). Ring angles carry a numerically verified +12° rotation so that no two spheres lie on a line of sight in any of the 8 views (min projected separation 11 px). Sphere radius 2.5 → 1.5 voxels (blobs ~6 px), measurement window ±10 → ±5 px — otherwise the neighboring blob's tail mixes into the centroid (up to 1.7 px bias, not a geometry error). First design idea (golden-angle spiral) discarded: the cone's z range is too narrow for 9 compact z steps, and no angle increment satisfies both checks.

### `[x]` T-11-11 — Zoom persists across slider changes (sinogram views)
- **Goal:** The Ctrl+wheel zoom (and the scroll position) of the six comparison views survives slider changes: the viewer stores both per view slot in `localStorage` and restores them when the iframe is rebuilt; double-click resets (and overwrites the storage).
- **Background:** User request: "keep zoom when changing slider of sinograms". Every Streamlit rerun rebuilds the `components.html` iframes — with a new image (new PNG data URI) the iframe is replaced and the zoom is gone. Slot ids (`sino-proj-meas` … `sino-row-diff`) keep the stores apart; equal slots share no key. An identical srcdoc does not reload the iframe at all according to browser verification (React leaves it in place) — the zoom is preserved there anyway.
- **Files:** `src/visualization/projection_panel.py` (`build_zoomable_image_html` with `view_id` + persistence, `_render_comparison_view`, six call sites), `tests/unit/test_projection_panel.py`, `tests/integration/test_ui_smoke.py` (existing only), `docs/plan.md`
- **Depends on:** T-11-01
- **Acceptance:** Zoom + scroll are stored per slot and restored after iframe rebuild; double-click resets; `AppTest` cannot drive iframes — browser verification needed; suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — browser verification (port 8514, demo phantom, sinogram inspection): Ctrl+wheel zooms (100 → 115 → 132.25 %), zoom holds across the poller reruns of a running FP (26 s) and the drain rerun; iframe rebuild simulated (element replaced, fresh document confirmed via `performance.timeOrigin`) → zoom restored from `localStorage` (132.25 %). One unit test pins the keys per slot. Test bar 422 → 423; lint clean.
### `[x]` T-11-12 — Native folder/file dialogs (Explorer popup) for DICOM and measurement paths
- **Goal:** Browse buttons next to the path text fields that open native Windows dialogs (tkinter `filedialog`): folder dialog in the Image expander (DICOM), 📁 Folder / 📄 File in the Measurements expander (.npy/.nii filters). The text fields remain the source of truth — the selection lands in their session state via an `on_click` callback, auto-scan/load continue unchanged.
- **Background:** Hand-typed paths are error-prone; audit finding #14 noted that the README promised a "folder picker" while the UI was a text field. The Tk root is created fresh per call (`withdraw`, `-topmost`, `destroy` in the `finally`) — the stable pattern for Streamlit non-main threads; without a display (headless/CI) the picker returns `None` instead of crashing.
- **Files:** `src/visualization/path_picker.py` (new), `src/visualization/sidebar.py`, `src/visualization/projection_panel.py`, `tests/unit/test_path_picker.py` (new), `README.md`, `docs/plan.md`
- **Depends on:** —
- **Acceptance:** 📂 Browse… writes the chosen folder to `data_path` (auto-scan applies as with manual entry); 📁/📄 write to `sinogram_path`; cancel does not change typed paths; headless → `None`; Tk root always destroyed; 8 new tests with faked dialogs, suite 0 skips; lint clean.
- **Status:** ✅ Done (Nov 26, 2026) — 4 unit tests for the picker (dialog wiring, file types, headless `None`, cancel + root lifecycle) + 4 callback tests (save/cancel, both expanders). Suite 431 / 0 skipped; lint clean. The 4 `test_release_push` tests fail in this shell due to missing `bash` on PATH (documented environment case, not task-related). The click on the native dialog itself cannot be checked automatically (native OS window, no AppTest) — button rendering verified in the browser, dialog clickthrough to be confirmed manually.

### `[x]` T-11-13 — Demo phantom choice: Kugelwald + single voxel as a cached choice
- **Goal:** The geometry-check phantoms from T-11-09/T-11-10 become a demo choice: a "Demo phantom" selectbox (Shepp-Logan head / Kugelwald spheres / single voxel) controls both demo entry points (sidebar button and empty-state button); each phantom gets its own geometry and its own FP cache under `data/cache/`.
- **Background:** User request: "store kugelwald and singlevoxel data as cache, choose demo phantom choice". The geometry-check phantoms use the default geometry with **8 projections per rotation** (45° steps — exactly the 8 views pinned by tests T-11-09/T-11-10), so the measured side (pure line integrals — no scatter, no noise) and a full-geometry FP are **bit-identical**. The phantom builders now live in `visualization/phantom.py` (single source of truth); the geometry tests import them instead of building their own volumes.
- **Files:** `src/visualization/phantom.py` (`create_single_voxel_hu`, `create_kugelwald_hu`, `DEMO_PHANTOM_LABELS`, `DEMO_FP_CACHE`, `create_dummy_geometry(phantom)`, `create_dummy_measured_sinogram(phantom=…)` with clean mode), `src/visualization/sidebar.py` (`load_demo_volume(phantom)`), `src/visualization/actions.py` (`enqueue_dummy_measurement(…, phantom)`), `src/visualization/projection_panel.py` (selectbox), `src/visualization/app.py` (empty state uses the choice), `tests/unit/test_phantom_choice.py` (new, 5 tests), `tests/unit/test_single_voxel_projection.py` + `tests/unit/test_kugelwald_projection.py` (builders imported), `AGENTS.md`, `docs/plan.md`
- **Depends on:** T-11-10, T-11-12
- **Acceptance:** Selection in the sidebar selectbox; Kugelwald/single-voxel measurement = pure line integrals (bit-identical to the FP, "spr" 0 / "i0" None in the params); own cache per phantom (`dummy_fp_kugelwald.npz`, `dummy_fp_single_voxel.npz`, Shepp-Logan unchanged `dummy_fp_standard.npz`); unknown phantom → ValueError; Shepp-Logan behavior unchanged (spr/i0/seed as before); suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 27, 2026) — 5 new tests (registry sync, 8-view geometries, clean line integral bit-identical for both check phantoms, cache roundtrip, unknown phantom); geometry tests use the shared builders; suite 436 / 0 skipped; lint clean. **Browser verification (port 8501):** "Demo phantom" = Kugelwald → 🎲 Generate → Run Forward Projection → Sinogram Inspection: **MAE 0 · RMSE 0 · SSIM 1.0000**, measured/simulated (8, 64, 512) — congruent. Note: the fingerprint now carries the phantom name — the existing Shepp-Logan cache is recomputed once (~13–23 s).

### `[x]` T-11-14 — Test-sharpening for scientific rigor (grilling results)
- **Goal:** Bring the geometry tests to a scientifically defensible level: tolerances in mm with measured baselines, an independent brute-force oracle test, dense angular coverage (72 views), a sanity test for the scatter/noise stage, and documentation of the limits of validity ("demo physics", device-dependent bit identity).
- **Background:** Grilling round: "are my tests scientifically good?". Measured facts: the previous 1-px tolerance was 25–2000× wider than the observed error (Kugelwald worst 0.041 mm, single voxel 0.0005 mm); the 8 views covered 0.35 % of the rotation; the scatter/noise stage was untested (it could silently go mute); a full-frame metric dilutes blob shifts (blobs cover only ~1.4 % of the frame — hence the signal-masked metric). Limits documented: the tests pin the convention (internal consistency), not physical validity against real scanners; projection crossings of two spheres are physically unavoidable and are skipped.
- **Files:** `tests/unit/test_kugelwald_projection.py` (72-view sweep, `_brute_force_view` oracle, sensitivity test, two-tier mm tolerance), `tests/unit/test_single_voxel_projection.py` (0.01-mm tolerance, device note), `tests/unit/test_phantom_choice.py` (+1 scatter/noise sanity), `src/visualization/phantom.py` (demo-physics note), `AGENTS.md`, `docs/plan.md`
- **Depends on:** T-11-10, T-11-13
- **Acceptance:** Kugelwald centroids in 72 views (5° steps) within the two-tier tolerance (0.15 mm isolated / 2.5 mm near a crossing, blend skip); brute-force oracle (2 views, 9 spheres) within 50 % of the local signal / max 0.1; sensitivity: mirrored / SID halved / spacing doubled → signal-masked difference > 0.02; Shepp-Logan demo: measured ≠ FP with a scatter/noise signature; suite green, 0 skips; lint clean.
- **Status:** ✅ Done (Nov 27, 2026) — all acceptance criteria met and measured: Kugelwald sweep across 72 views (most of the 648 sphere views measurable, crossings skipped), oracle agreement 26 % of the local signal (limit 50 %), sensitivities 0.056/0.066/0.061 (limit 0.02), scatter signature confirmed (mean < 0, std > 0.001). Test bar 436 → 439; lint clean.

### `[x]` T-11-15 — Demo re-recorded: GIF + voiced video update (new features, shorter wait times)
- **Goal:** `ctbeam_demo.gif` and the voiced `media/demo/ctbeam_demo_voiceover.mp4` show the state after T-11-01 through T-11-13: demo phantom choice with Kugelwald geometry check, queue window with a running entry, sinogram row (row sinogram), level/window expander, square comparison views. Wait times in the video shortened (trim of the spinner phases, denser script, faster Kugelwald run as the second act). The recording process is documented permanently (`docs/demo-recording.md`) and the recorder tool is tracked in the repo instead of in `%TEMP%`.
- **Background:** User request: "update the demo video, looking at previous demo versions and scripts, include newest features, shorten waiting times" + "there should be a doc how to do this". The first-generation CDP recorders (PowerShell, 2026-11-17) were in `%TEMP%` and are lost; the process was not reproducible. During recording, audit finding #15 was discovered (fast queue items are never applied without the next widget event) — the storyboard works around it with a harmless rerun poke.
- **Files:** `media/demo/record_screen.py` (new, CDP recorder + GIF ladder), `media/demo/storyboard.py` (new, choreography S1–S9), `media/demo/scenes.json` (new scene map + script), `ctbeam_demo.gif` (re-recorded), `docs/demo-recording.md` (new), `docs/audit-2026-11-13-findings.md` (#15), `docs/superpowers/plans/2026-11-17-demo-*.md` (references to the lost recorder corrected), `README.md` (GIF alt text), `docs/plan.md`
- **Depends on:** T-11-13
- **Acceptance:** GIF 1280×720, ≤ 32 MB, shows the new features legibly; MP4 with VO + burned-in subtitles, each scene verified with a mark; wait times trimmed (FP spinner via `trim`, Kugelwald run takes seconds in the video); suite unchanged green (no production code touched), lint clean; commit only the changed files (D-27).
- **Status:** ✅ Done (Nov 30, 2026) — recording with headless Edge 1440×810 (CDP screenshot polling, ~6.5 fps effective), GIF ladder stage 1 (7 fps / 1280 / 256 colors) stayed under the budget; VO en-US-MichelleNeural, 8 scenes, timing pinned from `meta.json` marks + contact sheets. Wait times: FP spinner compressed via `trim` to ~6 s of visible queue time; Kugelwald geometry check (8 projections, cached) shows a run that finishes in seconds. No production code touched — the test bar continues to be counted in AGENTS.md, lint for the changed files clean. **Follow-up (Dec 01, 2026):** subtitles showed sentence bits ("Load the demo phantom, a synthetic" / "Shepp-Logan head.") because `_wrap` cut every sentence into ≤44-char cues; now one cue per sentence, wrapped to ≤60-char display lines inside the cue (`_cue`), and a colon no longer splits a sentence (S6 "Results: …" is one cue). MP4, `.srt`, burned copy and `ctbeam_demo.gif` rebuilt (GIF keep ranges derived from `list_cut.txt` as frame spans); 15 cues, each a complete sentence, spot-checked in the burned video and the GIF. No production code touched.

## Phase 12 — Release Readiness (Nov 13, 2026)

Next milestone (grilling round of Nov 13, 2026): close the loose ends in deploy/env (T-73 CI route), plan hygiene, and helical FP verification. User decision: the helical FP belongs **in** the milestone, not after it.

### `[x]` T-104 — Helical FP verification and doc sync
- **Goal:** Secure the helical feed implementation (z-feed per projection, `b7b7279`) with tests and correct the outdated documentation.
- **Background:** `src/backend/forward_project.py` has computed a helical feed (`z_step = pitch * n_rows * row_spacing / ppr`) since `b7b7279`; `src/backend/parallelproj/geometry.py` applies per-projection z. The earlier T-94 note ("projector ignores pitch/table feed") is therefore outdated.
- **Files:** `tests/unit/test_forward_project.py` (helical tests), `src/backend/forward_project.py` (only if the tests reveal a gap), `docs/geometry.md`, `docs/plan.md` (T-94 note), spec in `docs/superpowers/specs/` (before implementation)
- **Depends on:** T-63, T-79
- **Implementation:**
  1. Write the spec (workflow: brainstorm → spec → plan) before implementing the tests.
  2. Tests: `pitch > 0` shifts projections along z measurably and reproducibly (the `z_step` formula is pinned); `pitch = 0` stays exactly circular (identical to the previous path); helical FP and 3D trajectory (`get_trajectory_positions` with `pitch > 0`) agree.
  3. Doc sync: add/align the helical section in `docs/geometry.md`.
- **Acceptance:** Helical tests green; `pitch = 0` behaves bit-identically to the previous behavior; `docs/geometry.md` and the T-94 note describe the current state; suite green, 0 skips.
- **Status:** ✅ Done (Nov 17, 2026) — 5 new tests in `test_forward_project.py` (slab shift: only the z=0 projection hits the attenuating plane, reproducible; `pitch = 0` circular and identical; exact z formula incl. `n_projections_total` and original index selection, detector rides on z; `z_step = 0` = pre-helix path; FP ↔ `get_trajectory_positions`, sources and central detector pixels, atol 1e-2 mm). Helical section in `docs/geometry.md`; test bar 351 → 356. No production change needed — the tests confirm the current state. Spec: `docs/superpowers/specs/2026-11-17-helix-fp-verification-design.md`, Plan: `docs/superpowers/plans/2026-11-17-helix-fp-verification.md`.

### `[ ]` T-105 — Publish image (GHCR + tarball)
- **Goal:** Customers can get the `:full` image without cloning the repo or building Docker.
- **Files:** `.github/workflows/ci.yml`, `scripts/export-image.sh`
- **Depends on:** T-73
- **Acceptance:** CI builds `:full` and `:slim` and pushes both to GHCR on `main`/tags; the `docker save` tarball is available as a release asset (offline route).
- **Status:** ⚠️ Open (Nov 17, 2026) — there is currently **no** push job; `ci.yml` contains only the data guard, lint, and tests.

### `[x]` T-106 — Image name `ctbeamstudio` and release versioning
- **Goal:** One commit builds two images; nevertheless "Release 1.0.0" must mean exactly one image. This adds a name, a tag scheme, and an automated release.
- **Files:** `Dockerfile`, `README.md`, `INSTALLATION.md`, `docs/versioning.md`, `docs/customer-docker-guide.md`, `scripts/run-docker.sh`, `scripts/run-docker.ps1`, `.github/workflows/release.yml` (new)
- **Depends on:** T-73, T-105
- **Acceptance:** Image named `ctbeamstudio` (container `ctbeamstudio`, volume `ctbeamstudio-cache`, tarball `ctbeamstudio-1.0.0-full.tar`); Python distribution remains `ct-viewer`, the conda env is `ctbeamstudio` (renamed 2026-12-01, D-30); `1.0.0`/`1.0`/`latest` all point to `full` and the same digest; `release.yml` aborts when the `pyproject.toml` version and the `v*` tag diverge, and attaches the digest + tarball to the GitHub release.
- **Status:** ✅ Done (Nov 17, 2026) — first real release run on Nov 17, 2026 green (run #1, `v1.0.0` → `54ab0f4`): lockstep check, build ~2 min (CI cache), tag+push via `release_push.sh`, digest `sha256:c62b760c…` in the release notes, asset `ctbeamstudio-1.0.0-full.tar.gz` 735 MB (gzip of 3.05 GiB, under the 2-GiB cap). `docker manifest inspect` without login confirms: pull without auth. Remaining: **immutable tags stay off** — the switch is package-wide and would reject the `1.0`/`latest` repoint the scheme needs (D-31, 2026-12-03); CI suite gate `362 passed, 0 skipped` before merge classification; T-105 (push on main/PR) open. Follow-up (2026-12-01, D-30): the conda env was renamed `ct-viewer` → `ctbeamstudio`; the image/package name and the distribution name are unaffected.

### `[x]` T-107 — Bring README and docs in line with the code
- **Goal:** Anyone coming via the repo (recruiters, contributors, customers) must not see a contradiction between the text and the running demo. The README is the public entry page.
- **Files:** `README.md`, `AGENTS.md`
- **Depends on:** T-67, T-68, T-69, T-104
- **Acceptance:**
  - Remove the roadmap statement that FP and comparison are "planned" — the comparison is the core feature up front.
  - Usage describes the real flow (three tabs, text input instead of "folder picker", `src/visualization/app.py`).
  - No promise the UI does not deliver (NumPy volumes), no links to untracked files.
  - The test bar in `AGENTS.md` matches the run.
- **Status:** ✅ Done (Nov 18, 2026) — README reorganized: core feature (simulated vs. measured) first, features by workflow (comparison / forward projection / geometry / viewer / engineering), roadmap → brief status section, usage switched to the three tabs, development section added, NumPy volume promise removed (no UI path). `AGENTS.md`: invented `slow` marker and "7 slow tests deselected" removed, `bash` prerequisite of `test_release_push.py` documented. Run: `362 passed`; the 4 errors in `test_release_push.py` are local (no `bash` on `PATH`), not caused by this change.

### `[x]` T-12-01 — Prepare release 1.1.0 (version bump and doc sync)
- **Goal:** The tree is in "release 1.1.0" state: one version number everywhere it is pinned, docs that describe the current image updated, and nothing else changed. Tagging and pushing stay a separate, deliberate step (versioning.md §3.1: only released code gets a tag).
- **Background:** 54 commits landed after `v1.0.0` (2026-11-17), all backwards compatible: action queue (T-109), scan projection count + 3D overlay toggle (T-110), row sinogram with shared level/window, zoom and centre-row default (T-11-01), square comparison views (T-11-03), FP blocked when parallelproj is missing (T-11-04), always-on queue window (T-11-07), sinogram level/window options (T-11-08), zoom persistence (T-11-11), native folder/file dialogs (T-11-12), demo phantom choice (T-11-13), GPU device-independent FP (T-08-01), source z offset (T-08-02), DICOM origin frame (T-01-01). SemVer: MINOR (versioning.md §4).
- **Files:** `pyproject.toml`, `.github/CITATION.cff`, `README.md`, `docs/INSTALLATION.md`, `docs/customer-docker-guide.md`, `docs/versioning.md`, `docs/plan.md`
- **Depends on:** T-106 (release workflow), T-11-13, T-11-15
- **Implementation:**
  1. `pyproject.toml` and `.github/CITATION.cff` → `1.1.0` (CITATION: `date-released: 2026-12-01`).
  2. Every place that pins the *current* image → `1.1.0`: README quick start (pull/run), `docs/INSTALLATION.md` (build/save/load), `docs/customer-docker-guide.md` (image line, tarball, pull, run commands, save, troubleshooting, update example). Generic examples in `docs/versioning.md` §1–§5/§11 and the `1.0.0` literals in `tests/unit/test_release_*.py` stay as they are.
  3. `docs/versioning.md` §9: `pyproject.toml` row → `1.1.0` (prepared, not yet tagged), "Last reviewed" → 2026-12-01, follow-up "record digest + tarball size after the `v1.1.0` run". `1.0.0` stays in the "Published images" row — it is still the image the registry serves.
- **Acceptance:** `pyproject.toml`, CITATION and every current-facing doc agree on `1.1.0`; `1.0.0` survives only as the published image, the historical ledger entries and the generic examples; `python scripts/check_docs.py` clean; suite green, 0 skips; tree clean before the tag.
- **Status:** ✅ Done (Dec 03, 2026) — bump + doc sync committed (`ac37abd`), then tagged `v1.1.0` (annotated) on `6b0ed4b` and pushed; `release.yml` green: image `ghcr.io/lhell/ctbeamstudio:1.1.0` live after ~160 s, digest `sha256:3039f8c2ec2b07ba2bbfba1841a6354d3cc518a9f49ee5566dfe92828bccbf78`, aliases `1.1` and `latest` resolve to the same digest (verified against the registry anonymously, not just the run log), `1.0.0` untouched, GitHub Release `v1.1.0` published 12:03 UTC with `ctbeamstudio-1.1.0-full.tar.gz` (750,939,399 bytes ≈ 751 MB, under the 2-GiB cap). `docs/versioning.md` §9 updated with digest, asset size and the previous release; immutable tags are not enabled and stay that way (D-31). Suite and docs check green before the tag.

## Phase 13 — Documentation (Nov 27, 2026)

From the docs audit of Nov 27, 2026 (F1–F12 / R1–R11; local only, not in the repo).
Detailed plan with effort order and verification commands:
`docs/superpowers/plans/2026-11-27-docs-audit-remediation.md`. The ledger is
the single source of status.

### `[ ]` T-13-01 — Installation path: clone URL, pinning, T-08-01 status
- **Goal:** An external user can follow the installation without failing on a wrong clone URL or contradictory notes.
- **Background:** Audit F1–F3 / R1–R3 (P0): `INSTALLATION.md:89,505` names a non-existent clone URL; `:381` recommends a pin that `:235` describes as broken; `:226,:398` report T-08-01 as open, `:244-259` as fixed.
- **Files:** `INSTALLATION.md`, `pyproject.toml`
- **Depends on:** –
- **Implementation:**
  1. Set the clone URL to `https://github.com/lhell/CTBeamStudio.git`, including the `cd` targets (`:90`, `:403`, `:506`).
  2. `pyproject.toml:60-62`: `your-org/CTOrientationViewer` → `lhell/CTBeamStudio`.
  3. Remove the troubleshooting pin at `:381`; align all pins with `environment.yml` (`parallelproj=1.10.*`, Python 3.11).
  4. Change `:226` and `:388-399` to the fixed-and-verified text already in `:244-259`.
- **Acceptance:** `grep -ri "CTOrientationViewer" *.md docs/*.md` shows no active instruction lines (historical notes excepted); a fresh clone from a temp directory succeeds; no pin is described as broken elsewhere; `grep -n "T-08-01" INSTALLATION.md` shows no "pending"/"wait".
- **Status:** ✅ Done (Nov 27, 2026) — clone URL and `cd` targets in `INSTALLATION.md` (2 blocks) changed to `CTBeamStudio`; `pyproject.toml` URLs to `lhell/CTBeamStudio`; troubleshooting pin switched to `parallelproj=1.10.*` plus `environment.yml` (1.3.* now only as a "don't" trap); all T-08-01 spots changed to fixed (no "until"/"wait"). Verification: `git ls-remote` and a fresh `git clone --depth 1` of the documented URL into a temp directory succeeded (then removed); remaining `CTOrientationViewer` occurrences are local paths, historical notes, or audit/ledger quotes. No code/test change — suite not re-run.

### `[ ]` T-13-02 — Single-source the test count
- **Goal:** There is exactly one authoritative current test count; all other docs point there.
- **Background:** Audit F5 / R4 (P1): 362 (`README.md:63`), 398 (`INSTALLATION.md`, 5 locations), 301 (`docs/local-environment.md:31`), 436 (`AGENTS.md:91`) — plus `AGENTS.md:117` "the same 398" against its own CPU baseline. F12: header `Stand: 2026-11-19` against entries from Nov 26/27.
- **Files:** `README.md`, `INSTALLATION.md`, `docs/local-environment.md`, `AGENTS.md`, `docs/plan.md`
- **Depends on:** –
- **Implementation:**
  1. Replace concrete numbers in `README.md`, `INSTALLATION.md`, and `docs/local-environment.md` with a reference to the baseline in `AGENTS.md` ("full suite, zero skips — current count in AGENTS.md").
  2. Align `AGENTS.md:117` with the CPU baseline (436 or a reference to the baseline section).
  3. Hard rule in `AGENTS.md`: current test counts live only there.
  4. Update the `Stand:` header of `docs/plan.md` in the same commit that edits the plan.
- **Acceptance:** No two `.md` files name different current test counts; the GPU sentence in `AGENTS.md` agrees with the CPU baseline; the hard rule exists; the header matches the newest entry.
- **Status:** ✅ Done (Nov 27, 2026) — `README.md`, `INSTALLATION.md` (6 locations), and `docs/local-environment.md` switched to "zero skipped + reference to AGENTS.md"; GPU sentence in `AGENTS.md` without a fixed number (reference to the baseline above), hard rule "current test counts only in AGENTS.md" added. `Stand:` header already 2026-11-27 (from T-13-01). Verification: `grep` across the four files shows only 436 as a current number and 301 as the historical "over the 301 baseline" note. No code/test change — suite not re-run.

### `[ ]` T-13-03 — Synchronize release state
- **Goal:** The public docs describe the actually published release, not the pre-release state.
- **Background:** Audit F4 / R5 (P1): `docs/versioning.md:204-215` "no tags / no images", while T-106 documents the release on Nov 17, 2026; `docs/customer-docker-guide.md:30` treats the publish job as non-existent; the README already pulls `:1.0.0`.
- **Files:** `docs/versioning.md`, `docs/customer-docker-guide.md`, `README.md`
- **Depends on:** T-106
- **Implementation:**
  1. §9 state table: `v1.0.0`, `ghcr.io/lhell/ctbeamstudio:1.0.0`, digest `sha256:c62b760c…` (from T-106).
  2. §10 (`:244`): remove "first real run; until then".
  3. `docs/customer-docker-guide.md:30`: the publish job exists (T-105/T-106 have run).
  4. Check the README pull tag against the latest release tag.
- **Acceptance:** No file claims the release or publish job is missing; the state table and README tag agree with T-106.
- **Status:** ✅ Done (Nov 27, 2026) — `versioning.md` §9 updated to the actual state (`v1.0.0` from Nov 17, image + aliases, full digest `sha256:c62b760c…` from the release notes, 735-MB asset, `release.yml`); §10 describes the first real run instead of "until then"; follow-ups: immutable tags manually, T-105 open, old local images. `customer-docker-guide.md`: registry note corrected to T-106, tarball name to `.tar.gz` (matching the release asset). Verification: `git tag --list` contains `v1.0.0`, the GitHub release `v1.0.0` and the README pull tag `1.0.0` agree. No code/test change — suite not re-run.

### `[ ]` T-13-04 — Rebuild the docs index
- **Goal:** `docs/README.md` is a reliable guide, not an outdated directory with invented file names.
- **Background:** Audit F6 / R6 (P2): task span "T-01 to T-107", underscore names instead of hyphenated files, 1 of 15 specs and 8 of 20 plans, five core documents missing, the parallelproj plan marked "In Progress" although T-63 is finished.
- **Files:** `docs/README.md`
- **Depends on:** –
- **Implementation:**
  1. Replace the task span with a reference to `plan.md` (stops the drift).
  2. Match every file name exactly to disk (underscores → hyphens).
  3. Add the missing core documents: `actions.md`, both audits, `customer-docker-guide.md`, `public-release-cleanup.md`, `issues/slow-dicom-scanning.md`.
  4. Complete the spec/plan list; check all status markers against the ledger.
- **Acceptance:** Every index file name exists exactly; every core document under `docs/` appears; no status marker contradicts the ledger.
- **Status:** ✅ Done (Nov 30, 2026) — `docs/README.md` completely rebuilt: 13 core documents, 2 issues, 7 protocols, 1 research note, 13 specs, and 20 plans with exact file names and links; task span and status markers replaced by a reference to `plan.md` (no more source of drift). Verification: all relative links in the index resolved via PowerShell test — 0 missing targets. `Stand:` header raised to 2026-11-30 (rule from T-13-02). No code/test change — suite not re-run.

### `[ ]` T-13-05 — Broken references and old loader paths
- **Goal:** Relative links point into the repo, not into nowhere; paths follow the D-9 structure.
- **Background:** Audit F7/F8, R7/R8 (P2): `docs/issues/4-streamlit-progress-bar.md:33` points to a non-existent file; `docs/audit-2026-11-13-findings.md:42-43` to two artifacts outside the repo; `docs/issues/slow-dicom-scanning.md:19` and `docs/public-release-cleanup.md:11-12` to `src/visualization/loaders/` (since Nov 4, 2026: `src/backend/loaders/`).
- **Files:** `docs/issues/4-streamlit-progress-bar.md`, `docs/audit-2026-11-13-findings.md`, `docs/issues/slow-dicom-scanning.md`, `docs/public-release-cleanup.md`
- **Depends on:** –
- **Implementation:** Either redirect missing targets to real files or mark them as removed/external; change loader paths to `src/backend/loaders/`.
- **Acceptance:** All relative links between repo `.md` files resolve; `grep -rn "src/visualization/loaders" docs/` returns nothing except clearly dated historical notes.
- **Status:** ✅ Done (Nov 30, 2026) — `issues/4-streamlit-progress-bar.md` now points to `../progress/protocol_day03.md` (Day 03, T-20); the two GPU artifacts in `audit-2026-11-13-findings.md` are marked as external (not in the repo); loader paths in `issues/slow-dicom-scanning.md` and `public-release-cleanup.md` corrected to `src/backend/loaders/`. Verification: all relative `.md` links in the repo resolved via PowerShell — 0 missing targets; `src/visualization/loaders` now appears only in audit quotes, historical ledger entries, and dated protocols. No code/test change — suite not re-run.

### `[x]` T-13-06 — Orphans, mkdocs note, coverage gaps
- **Goal:** Even the orphaned docs are discoverable, and the docs describe what actually exists.
- **Background:** Audit F9–F11 / R10 (P3): eight orphaned docs; `INSTALLATION.md:494` recommends `pip install mkdocs` although there is no `mkdocs.yml`; no overview for nine visualization modules, the backend API, the 37-file test suite, or the CI lint scope difference.
- **Files:** `docs/README.md`, `INSTALLATION.md`, new overview page(s)
- **Depends on:** T-13-04
- **Implementation:** Link orphans or move them to `archive/`; remove the mkdocs note; add a short module/test suite overview; document the CI scope (`--select=E9,F63,F7,F82`) vs. local (`--ignore=…`); reference `scripts/run-local.*`.
- **Acceptance:** No orphaned docs; the mkdocs mention is consistent with reality; every gap from F11 has a place.
- **Status:** ✅ Done (Nov 30, 2026) — `INSTALLATION.md`: `pip install mkdocs` block removed (no site generator in the repo; mkdocs now appears only in audit quotes and ledger history). New page `docs/codebase-overview.md` covers the 12 backend modules, 16 visualization modules including `views/`, the 37-file test suite (32 unit / 2 integration / 2 root + `conftest.py`), and the three launchers; note that `scripts/run-local.*` use bare `python` and `run_app.cmd` activates the conda env. `LINTING.md` § CI/CD Checks now documents CI `--select=E9,F63,F7,F82` + `black --check` / `isort --check-only` versus local `--ignore=…`, including auto-format vs. check. `docs/README.md` links the new page; orphans are already all covered by the index from T-13-04. Verification: all relative `.md` links in the repo resolved (0 missing targets), 0 orphaned docs under `docs/`. No code/test change — suite not re-run."

### `[x]` T-13-07 — CI consistency check for docs
- **Goal:** The next drift is found by CI, not by the next audit.
- **Background:** Audit R11 (P3): F5/F6/F12 show a pattern — `plan.md` current, everything user-facing stale.
- **Files:** `.github/workflows/ci.yml`, new script under `scripts/`
- **Depends on:** T-13-02, T-13-04
- **Implementation:** (1) Resolve all relative `.md` links; (2) detect conflicting current test counts; (3) run in the existing lint/test job, 0 skips.
- **Acceptance:** CI fails on a broken docs link and on a duplicate, outdated test count.
- **Status:** ✅ Done (Nov 30, 2026) — `scripts/check_docs.py` (stdlib-only, `--root` for tests) checks all relative Markdown links (including URL escapes; anchors and external URLs excluded) and enforces the single-source rule: current test counts only in `AGENTS.md`, historical counts in ledger/audits/protocols/specs/issues and error scenarios (`N passed / M failed`) remain allowed. New step in the `lint` job of `.github/workflows/ci.yml`; `LINTING.md` and `docs/codebase-overview.md` document the check. 8 new tests in `tests/unit/test_docs_check.py` (broken link, stale/duplicate count, history exceptions, external/escaped links, missing baseline, failure pattern). Verification: `python -m pytest -q -rs` → **447 passed, 0 skipped** (Git Bash on `PATH`, so the 4 `test_release_push` tests run); `check_docs.py` → 69 files / 94 links clean; CI flake8 scope → 0 findings; Black/Isort clean on the changed Python files. Whole-repo checks only flag parallel user files: Black `media/demo/record_screen.py`, Isort `media/demo/work/inspect_s1.py` (both untouched). AGENTS.md test bar raised to 447. No production code change."

### `[x]` T-13-08 — German docs to English (done)
- **Goal:** Consistent language in the public repo.
- **Background:** Audit R9 (P2) — explicitly requested by the maintainer, deliberately **not** performed in the audit. The maintainer approved the translation on 2026-11-30; new ledger entries are English as of this task, while existing T-/D numbers stay immutable.
- **Files:** `docs/plan.md`, `AGENTS.md`, `docs/data.md`, `docs/testing-setup-hint.md`, `docs/issues/`, `docs/progress/`, `docs/research/`
- **Depends on:** Maintainer decision (granted 2026-11-30)
- **Acceptance:** No German in `docs/*.md`; AGENTS.md conventions adjusted; T-/D numbers unchanged.
- **Status:** ✅ Done (Nov 30, 2026) — full ledger translated (1269 lines, all 109 T-IDs, 29 D-IDs and status markers preserved); protocols, issue note, data docs and German superpowers specs/plans translated too. AGENTS.md and `docs/README.md` no longer describe the ledger as German; D-29 records the superseded deferral. Dated design docs that describe the old German-ledger decision keep that text as history, with a note in the agent-context spec. Verification: German-word scan over `docs/` finds only the proper name `Kachelrieß` plus LaTeX `\hat` false positives; `check_docs.py` and the repo-wide relative-link scan pass. No code or tests changed — suite not re-run.

## Schedule (Days 1–16)

| Day | Date | Tasks |
|---|---|---|
| 1 | Wed, 14.10. | T-01 through T-04 ✅ |
| 2 | Thu, 15.10. | T-10 ✅, T-13 ✅ |
| 3 | Fri, 16.10. | T-11 ✅, T-12 ✅, T-20 ⚠️, T-22 ✅ |
| 4 | Mon, 19.10. | T-14 ✅, T-20 ✅, T-32 ✅ |
| 5 | Tue, 20.10. | T-30 ⚠️, T-33 ⚠️ |
| 6 | Fri, 23.10. | T-21 ✅, T-30 ✅, T-33 ✅ |
| 7 | Fri, 24.10. | T-23 ✅ (3D visualization with Plotly) |
| 8 | Mon, 26.10. | T-50 through T-55 ✅ (Projection Geometry) |
| 9 | | T-56 ⚠️, T-57 through T-60 ⚠️ (Docker) |
| 10 | | T-61 through T-70 ⚠️ (Parallelproj Forward Projection) |
| 11 | Fri, 06.11. | T-67 ✅, T-68 ✅, T-69 ✅, T-70a–d ✅, T-79 ✅ (backend in app + behavior tested) |
| 12 | Mon, 09.11. | T-83 ✅, T-84 ✅, T-85 ✅ (background start, in-canvas geometry switch, empty state; T-82 shelved) |
| 13 | Thu, 12.11. | T-90 ✅ through T-99 ✅ (axis order for DICOM + immediate application; mandatory env, 0 skips; lazy subset reads for sinograms; dummy measurement for the demo phantom; 3D view in the real FP world coordinate system; demo origin centered; automatic dummy measurement on demo image load; sinogram views at correct spacing; measurement loading loads the whole file; geometry loading in the Geometry tab) |
| 14 | Thu, 12.11. | T-101 ✅ (Shepp-Logan phantom rotated by 90° — classic disk in the coronal plane, first anterior projection shows the upright oval; camera presets front=+X; geometry.md coordinate section consolidated) + T-102 ✅ (geometry also carried along when loading .npy/NIfTI measurements — default 2304 projections/rotation) |
| 15 | Fri, 13.11. | Grilling round (plan.md): T-104 planned (helical FP verification; z-feed landed in `b7b7279`), part of the release-readiness milestone; T-73 → CI route (smoke + < 400 MiB in CI, no local Docker); T-23.8 ✅ covered by T-94; T-61 ✅ by design (conda-only); T-56a ❌ dropped; mouse wheel → backlog; T-76/T-77 → research backlog; completed sections deduplicated, Day 13 date corrected |
| 16 | Tue, 17.11. | T-104 ✅ (helical FP verification: 5 new tests — slab shift with `z_step = 3 mm`, `pitch = 0` circular, exact z formula incl. original index, `z_step = 0` = pre-helix path, FP ↔ 3D trajectory; `docs/geometry.md` helical section; test bar 351 → 356) |

## Research backlog (Nov 13, 2026 — not scheduled)

T-75 through T-77 have been removed from the current project scope (T-75 came here
from the 3D phase, T-76/T-77 from the grilling round on Nov 13, 2026); the
T numbers remain referenceable. Reactivation via a dedicated spec (workflow:
brainstorm → spec → plan).

### `[ ]` T-75 — Desktop app wrapper (Future)
- **Goal:** Launch Streamlit as a desktop app without a browser.
- **Files:** `src/visualization/desktop_launcher.py`
- **Options:**
  1. **streamlit-desktop-app** (PyPI) - PyInstaller support, stable
  2. **streamlitrunner** (PyPI) - Simple wrapper
  3. **pywebview** manually - More control
- **Windows Requirements:** .NET Framework > 4.0, Edge WebView2
- **Implementation:**
  ```python
  # Start streamlit in background thread, wrap in pywebview window
  ```
- **Status:** ⚠️ Research

### `[ ]` T-76 — FDK / analytical reconstruction
- **Goal:** Implement the FDK algorithm for CBCT reconstruction.
- **Files:** `src/reconstruction/fdk.py` (on reactivation, check: numerical code belongs under D-9 in `src/backend/`)
- **Depends on:** T-61
- **Implementation:**
  1. Pre-weighting (FDK weight)
  2. FFT-based filtering (Ram-Lak, Shepp-Logan)
  3. Parker weighting for short-scan
  4. Cone-beam backprojection
- **Options:** ASTRA (existing), TomoPy, or custom implementation
- **Status:** ⚠️ Research backlog (Nov 13, 2026) — removed from the current scope; reactivation with a dedicated spec.

### `[ ]` T-77 — Phantomless geometry calibration
- **Goal:** Estimate geometry from projection data without a calibration phantom.
- **Files:** `src/calibration/geometry_calibration.py`
- **Depends on:** T-63, T-76
- **Implementation:**
  1. Feature extraction (edges, features)
  2. Feature tracking across projections
  3. Bundle adjustment: optimize geometry + 3D points
  4. DCC-based regularization
- **Status:** ⚠️ Research backlog (Nov 13, 2026) — removed from the current scope; depends on T-76.
- **See also:** `docs/research/phantomless-geometry-calibration-helix-cbct.md`

## Decision Log

| # | Date | Decision | Rationale |
|---|---|---|---|
| D-1 | 2026-10-13 | `pydicom` instead of SimpleITK | lightweight, no ITK builds |
| D-2 | 2026-10-13 | No gantry tilt support in v1 | rare in AAPM data, high effort |
| D-3 | 2026-10-13 | Separate viewer and training dependencies | image without Torch |
| D-4 | 2026-10-13 | No data in the repo or image | the Challenge 2016 DUA prohibits redistribution |
| D-5 | 2026-10-13 | Only link to AAPM 2016, no download script | no public API endpoint |
| D-6 | 2026-10-13 | `.npy` contains raw HU → no rescaling | verified in `preprocess_aapm.py` |
| D-7 | 2026-10-13 | Keep the phantom despite the AAPM option | license-free quickstart and screenshots |
| D-8 | 2026-10-24 | Plotly instead of PyVista for 3D | no VTK compatibility issues on Windows |
| D-9 | 2026-11-04 | Separate numerical backend from UI: `Volume`, `ProjectionGeometry`, `forward_project`, loaders (dicom/npy/projection) into `src/backend/` | one-way dependency `visualization` → `backend`; `parallelproj` lazy import |
| D-10 | 2026-11-09 | Startup loads nothing automatically; "Clear Cache" leads to the same empty state | Startup and cache reset are one state, one path; the user selects image data or the demo phantom |
| D-11 | 2026-11-09 | Geometry overlay via Plotly `updatemenus` in the canvas instead of `st.toggle`/rerun | client-side toggling without a script rerun; PyVista cannot carry an interactive switch as a static PNG (T-82) |
| D-12 | 2026-11-09 | `pitch = 0.0` as default = circular cone-beam scan | matches the setup of the measurement data; only negative pitch is technically meaningless |
| D-13 | 2026-11-10 | Viewer switcher `All`/`2D`/`3D` via `st.radio(horizontal=True)` instead of `st.segmented_control` | `segmented_control` only exists from 1.40 onward; the upper bound remains `<1.40` because of `use_column_width` |
| D-14 | 2026-11-10 | Collapse via column ratio `0.0001` instead of `0` | renders exactly 0 px; a literal `0` is rejected by `st.columns` with `StreamlitInvalidColumnSpecError` |
| D-15 | 2026-11-10 | Switcher **outside** the columns | in a collapsed column it would be unreachable and the user would be trapped in that view |
| D-16 | 2026-11-10 | `VIEWER_HEIGHT_PX = 700` (not 900) + `SCENE_DOMAIN_Y = [0.2, 1]` | at 900 px the canvas began 362 px below the page top and the scene ran out of the image; Plotly otherwise centers 3D scenes in the canvas |
| D-17 | 2026-11-10 | MPR images with `use_column_width=True`, no fixed pixel cap | a fixed cap overflows in a narrow column (measured: 260 px in 201 px); the 1:2 ratio instead keeps the stack at 685/700 px |
| D-18 | 2026-11-10 | No custom fullscreen code — use Streamlit's `stFullScreenFrame` | `st.image` comes with "View fullscreen", Streamlit injects the same mechanism as a modebar button into `st.plotly_chart` (`modeBarButtonsToAdd`); 3D fullscreen verified (`399×700` → `1088×612`), image fullscreen does not scale the image |
| D-19 | 2026-11-12 | `axis_order` applies to all formats; a DICOM folder is transposed according to the declaration instead of ignored | The `(proj,row,col)` stack is structurally unambiguous, but anyone who stored the detector axis swapped must be able to say so — otherwise the only way to correct it is repacking the files |
| D-20 | 2026-11-12 | Axis order is applied **immediately** on change, not only on the next load click | The user judges the selection by the image; a control that appears to do nothing is considered broken (reported bug) |
| D-21 | 2026-11-12 | Project commands run exclusively in the conda env `ct-viewer`; a skip in a test run is a defect | `parallelproj_c.dll` is on `PATH` only in the activated env — a system interpreter *skips* the parallelproj tests instead of running them; that looks green but is lost coverage |
| D-22 | 2026-11-12 | `nibabel` is in `dev` **and** in `nifti`; no `cpu`/`gpu` extra | The suite covers NIfTI, so the test dependency must be in `dev` — otherwise a green run silently skips four tests. `parallelproj` is conda-forge-only and cannot be a pip extra; pip accepts a non-existent extra without warning and installs nothing |
| D-23 | 2026-11-12 | Dummy measurement buffers only the **ideal** FP on disk (`data/cache/`, gitignored); scatter/noise stay live; phantom centered on the rotation axis; FP selection is preset to "all" | The FP is the only expensive step (~10–20 s CPU) — buffering makes every further click ~3.5 s; live scatter keeps `spr`/`i0`/`seed` adjustable without re-projection; without centering, the demo origin (0,0,0) parks the head outside the FOV and cone (measured); "all" lets one click on "Run Forward Projection" reproduce the measurement form exactly. No committed binary files (CI data guard, hard rule) |
| D-24 | 2026-11-12 | 3D view positions the volume at the **real DICOM origin** in the FP world coordinate system instead of schematically centered; detector plane at `sdd - sid` instead of `-sdd` | The view should show what the FP actually computes (reported bug: 3D plot central ray through the phantom center, FP phantom at the top of the detector). With origin (0,0,0) the demo head parks in the `+` octant — the discrepancy becomes visible instead of hidden; SDD is measured from the source, the plane was `sid` mm too far out |
| D-25 | 2026-11-12 | Demo phantom origin centered on the rotation axis (T-95); the dummy measurement is generated automatically when loading the demo image instead of only via button (T-96) | With origin (0,0,0) the demo head parked in the `+` octant — since T-94, FP and the 3D view intentionally showed it off-center; centered, FP, 3D view, and MPR readout agree. The measurement is part of the demo experience: anyone loading the demo image wants the full comparison without an extra click (FP buffering makes the automatic path ~3.5 s) |
| D-26 | 2026-11-18 | The plan sorts tasks by **topic**; T numbers are never reassigned and never reordered | The numbers appear in code, tests, CI, specs, and commit messages (nearly 800 occurrences); thematic renumbering would break history and references without helping the reader. The phase carries the topic, the number stays stable — tasks move when reordered, numbers do not |
| D-27 | 2026-11-26 | A commit contains **only** the files from its own session (`git add <file>`); `git add .` / `git add -A` / `git commit -a` are off-limits | The tree may contain the user's unrelated or half-finished changes — blanket staging drags them in unchecked. `git status --short` before staging is part of the definition of done |
| D-28 | 2026-11-27 | Public docs get their own phase 13 (`T-13-xx`) instead of being spread across existing phases | No existing phase has docs as its topic; T-104/T-107 were one-offs, not a home for systematic docs hygiene |
| D-29 | 2026-11-27 (superseded 2026-11-30) | Audit R9 (DE → EN) was deferred until explicit maintainer approval; T-13-08 executed it on 2026-11-30 and the ledger is now English | The maintainer wanted the translation eventually; the audit did not perform it. Approval was given on 2026-11-30, so the German-ledger convention in AGENTS.md was retired; T-/D numbers are unchanged |
| D-30 | 2026-12-01 | Conda env renamed `ct-viewer` → `ctbeamstudio`; `INSTALLATION.md`, `LINTING.md`, `SECURITY.md` filed under `docs/`; `run_app.cmd` under `scripts/`; demo GIF and storyboard export under `media/demo/`; `.opencode/` and `.streamlit/` untracked | The root should read as project entry points only (README, AGENTS, LICENSE/NOTICE, packaging/build files). Build-critical files stay at the root because tools hardcode them (`pyproject.toml`, `environment.yml`, `Dockerfile`, `.gitignore`, `.dockerignore`); per-machine agent/Streamlit config is local state, not source |
| D-31 | 2026-12-03 | GHCR immutable tags stay **off**; the T-106 follow-up "enable immutable tags in the package settings" is dropped | The setting is package-wide and would reject exactly the repoint the tag scheme depends on (`1.1`, `latest`). The `v1.1.0` run repointed both successfully; with immutability on, the release would still go green and `latest` would silently keep pointing at the previous version. Reproducibility comes from the digest in the release notes, not from a registry switch (versioning.md §7) |

## Open Questions

### Done (Days 4-7)
- Window preset for startup: `abdomen` ✅ (default in T-20)
- Hover coordinates implemented ✅
- Keyboard navigation (arrows, Home/End, Tab) ✅
- Jump buttons (⏮/⏭) ✅
- T-23: 3D visualization with Plotly ✅ (Oct 24, 2026)
  - Iso-surface and volume rendering
  - Source/detector visualization with auto/manual mode
  - Opacity Controls, Camera Presets, Downsample
  - Slice options as popover (formerly: expander) — T-86
  - Viewer layout `All`/`2D`/`3D` with stacked MPR planes — T-86

### Still open
- ~~T-23.8: Tests for volume3d.py~~ — ✅ covered by T-94 (`tests/unit/test_volume3d.py`, 5 tests; Nov 13, 2026)
- Mouse-wheel scrolling over images — ⚠️ Backlog (Nov 13, 2026), UX polish together with T-87
- ~~T-61: parallelproj dependency~~ — ✅ Done by design (Nov 13, 2026): conda-only, documented as mandatory (`AGENTS.md`, `environment.yml`)
- ~~T-104: helical FP verification and docs sync~~ — ✅ Done (Nov 17, 2026): 5 helical tests, `docs/geometry.md` helical section, test bar 356

## Implementation Notes

### 3D Visualization Features

| Feature | Description |
|---------|-------------|
| Render Mode | Iso-Surface (Plotly). PyVista shelved — see T-82 |
| Geometry Overlay | "Show projections" checkbox in the 3D options, plus "Trajectory Downsample"; the scan's projection count lives in the Geometry tab and also drives the forward projection |
| Opacity Controls | Volume Opacity (0.1-1.0), Surface Opacity (0.1-1.0) |
| Camera Presets | iso, front, back, left, right, top, bottom |
| Source/Detector | Auto or manual positioning |
| Isocenter | Auto (from volume center) or manual (x, y, z) |
| Downsample | 1x, 2x, 4x (default) for performance |
| Layout | `All` / `2D` / `3D` switcher; MPR stacked left, 3D right; option panels float as popovers |

### Key Functions in app.py
| Function | Purpose |
|----------|---------|
| `setup_image_interaction()` | JavaScript for keyboard/click navigation via components.html |
| `slice_slider()` | Slider + anchor div + jump buttons |
| `to_isotropic()` | Resample for correct aspect ratio |
| `clamp_slice_state()` | Clamp session state values before widget creation |
| `viewer_column_spec()` | Column widths for a viewer mode (`All` = `[1, 2]`) |
| `viewer_has_mpr()` / `viewer_has_3d()` | Whether a mode renders that side at all |

### Key Functions in mpr.py
| Function | Purpose |
|----------|---------|
| `extract_slice()` | Extract 2D slice from 3D volume |
| `AXIS` | Mapping: axial→0, coronal→1, sagittal→2 |

### Key Functions in dicom.py
| Function | Purpose |
|----------|---------|
| `scan_series()` | Fast scanning by subdirectory (no DICOM reads) |
| `load_dicom_series()` | Load DICOM files into Volume |
| `SeriesInfo` | Dataclass with `files` attribute |

### Key Functions in volume3d.py
| Function | Purpose |
|----------|---------|
| `create_volume_figure()` | Create Plotly figure with isosurface or volume rendering |
| `add_source_detector_figure()` | Add source and detector markers to figure |
| `get_volume_center()` | Calculate center of volume for isocenter |
| `downsample_volume()` | Downsample volume for performance |
| `extract_isosurface()` | Extract isosurface using marching cubes |

### Commands
```bash
# Run server
python -m streamlit run src/visualization/app.py --server.headless true --server.port 8501

# Run tests
python -m pytest tests/ -v
```

## Risks

| Risk | Countermeasure |
|---|---|
| DUA violation | T-03 guards, T-42 note, phantom in the image |
| Data in Git history | T-02 before first push |
| MPR distorted with anisotropic spacing | T-14 spacing-based aspect ratio + test |
| Normalized `.npy` files sneak in | T-12 `assert_hu` aborts |
| MPR stack overflows in a narrow column | T-86: `use_column_width=True` instead of a pixel cap; 1:2 ratio keeps the stack at 700 px |
| `VIEWER_HEIGHT_PX` too high → 3D below the fold | T-86: 700 px + `SCENE_DOMAIN_Y = [0.2, 1]` |
| Schedule slips | T-23 is explicitly optional |

