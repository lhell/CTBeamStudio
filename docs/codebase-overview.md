# Codebase overview

A map of what is on disk: the backend API, the Streamlit UI modules, the test
suite, and the launcher scripts. For task numbers and status see
[`plan.md`](plan.md); for the full document index see
[`README.md`](README.md).

## Architecture boundary

Dependency direction is one-way: `src/visualization/` imports
`src/backend/`, never the reverse (decision D-9 in `plan.md`). Backend code is
Streamlit-free and testable without a UI. Volumes are stored in HU internally;
windowing converts to display units at the edge, and forward projection
consumes attenuation in 1/mm (`backend/attenuation.py`). `parallelproj` is an
optional, lazily imported dependency.

## Backend (`src/backend/`)

| Module | Responsibility |
|--------|----------------|
| `volume.py` | `Volume` dataclass — CT data exchange (pixels, spacing, origin, HU array) |
| `geometry.py` | `ProjectionGeometry` dataclass — cone-beam geometry and projection trajectories |
| `attenuation.py` | HU ↔ linear attenuation conversion (water-equivalent approximation, 1/mm) |
| `forward_project.py` | Forward projection entry point; lazy optional `parallelproj` import |
| `loaders/dicom.py` | DICOM series discovery/loading via `pydicom` |
| `loaders/npy.py` | `.npy` volume and series loading |
| `loaders/projection.py` | Loading measured projection images |
| `loaders/sinogram.py` | Sinogram loading, including lazy subset reads |
| `parallelproj/geometry.py` | Geometry adapters for parallelproj |
| `parallelproj/shape.py` | The only place volume/projection tensor shapes change convention |
| `parallelproj/projector.py` | Joseph 3D line-tracer wrapper (cone-beam projector) |
| `parallelproj/layers.py` | PyTorch autograd layers around the linear operators |

The conceptual coordinate-frame definition lives in
[`geometry.md`](geometry.md); this page describes the code, not the maths.

## Visualization (`src/visualization/`)

| Module | Responsibility |
|--------|----------------|
| `app.py` | Streamlit entry point and tab layout |
| `sidebar.py` | Sidebar controls (folder selection, series loading, settings) |
| `actions.py` | Definitions of the four long-running UI actions (`run` / `apply`) |
| `action_queue.py` | Session-scoped FIFO queue on one daemon thread per session (see [`actions.md`](actions.md)) |
| `background_load.py` | Background startup volume load; UI polls one stored outcome |
| `volume_cache.py` | Caching and persistence for loaded volumes |
| `geometry_cache.py` | JSON-backed persistence of the last projection geometry |
| `mpr.py` | Multi-planar reconstruction / reslicing of CT volumes |
| `windowing.py` | HU → 8-bit grayscale conversion |
| `display_units.py` | Switching the MPR display between HU and attenuation |
| `comparison.py` | Real vs. simulated projection metrics and comparison figures |
| `path_picker.py` | Native folder/file picker dialogs for the local app (Tk per call) |
| `phantom.py` | Shepp–Logan demo phantoms (2D slice, true-ellipsoid 3D, Kugelwald, single voxel) |
| `projection_panel.py` | Helpers for the sinogram / forward-projection tabs; rendering wrappers |
| `volume3d.py` | 3D volume visualisation (scipy, plotly, pyvista) |
| `views/` | Shared view helpers for the comparison panels |

## Test suite (`tests/`)

37 Python files: 36 `test_*.py` modules plus `conftest.py`.

| Location | Files | Scope |
|----------|-------|-------|
| `tests/unit/` | 32 | Backend units (geometry, volume, attenuation, loaders, forward projection, parallelproj), UI helpers (queue/actions, caches, windowing, MPR, path picker, comparison), release-tag checks |
| `tests/integration/` | 2 | End-to-end projection workflow (`test_projection_workflow.py`) and UI smoke (`test_ui_smoke.py`) |
| `tests/` (root) | 2 + `conftest.py` | Dummy measurement and phantom tests; shared `sys.path` setup |

Run the **whole** suite with `python -m pytest -q -rs` inside the conda env
`ctbeamstudio`. The `-rs` flag makes skips visible; a skipped test is treated as a
defect in this repo. Current pass counts are kept in a single place — see the
Test bar in `AGENTS.md` — not duplicated here.

AppTest instances are module-scoped on purpose: a starter takes several seconds,
so do not add per-test `run_every` fragments or interactive modebar checks to
the suite; verify those in the browser instead.

`tests/unit/test_docs_check.py` covers `scripts/check_docs.py`, the CI docs
consistency check: broken relative Markdown links and conflicting current test
counts fail the build (T-13-07).

## Running the app locally

| Entry point | What it does |
|-------------|--------------|
| `scripts/run_app.cmd` | Activates the `ctbeamstudio` conda env, then starts Streamlit — the recommended way, because `parallelproj` lives only on conda-forge |
| `scripts/run-local.ps1` | Starts Streamlit in a background PowerShell job and opens `http://localhost:8501` |
| `scripts/run-local.bat` | Same convenience launcher for `cmd`: starts Streamlit and opens the browser |

The `scripts/run-local.*` launchers call bare `python`; activate `ctbeamstudio`
first (or use `scripts/run_app.cmd`) or forward projection will silently return zeros.

Lint scope differs between local runs and CI — see the
[CI/CD Checks section](LINTING.md#cicd-checks) before pushing. Installation
variants and the Docker image are described in
[`INSTALLATION.md`](INSTALLATION.md).
