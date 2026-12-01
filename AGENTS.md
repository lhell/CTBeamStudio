# CTBeamStudio — Agent Instructions

Streamlit CT viewer with forward-projection comparison (repo dir: CTOrientationViewer).

## Architecture
- `src/backend/` — numbers and data: `Volume`, `ProjectionGeometry`,
  `forward_project`, `attenuation`, `loaders/` (dicom, npy, projection, sinogram).
- `src/visualization/` — Streamlit UI only. Dependency is one-way:
  visualization → backend, never the reverse (ledger D-9).
- `parallelproj` is an optional lazy import.
- Data is HU internally; display/windowing converts at the edge. Forward projection
  consumes attenuation in 1/mm (`src/backend/attenuation.py`).

## Before you start
- Read your task's entry in `docs/plan.md` (English; single source of truth;
  T-numbers, acceptance criteria, decision log).
- Check `docs/superpowers/specs/` and `docs/superpowers/plans/` for existing design
  docs on the area you touch.
- Check `docs/audit-2026-11-13-findings.md` for open audit findings before
  starting work on the area you touch; update an item's Status there when you
  fix it.

## Environments — the conda env is mandatory

**Every command that imports this project runs inside the conda env `ctbeamstudio`.**
Do not run project code, pytest, or the lint tools with a bare system interpreter.

| Command | Where it runs |
|---|---|
| pytest, streamlit, any `import backend.*` / `import visualization.*` | conda env `ctbeamstudio` |
| flake8, black, isort | conda env `ctbeamstudio` (installed via `.[dev]`) |

`.[dev]` is the only extra needed to run the suite: it includes `nibabel`, so the
NIfTI tests run instead of skipping. Never install a non-existent extra — pip
accepts `.[anything]` **without any warning** and silently installs nothing.

The env exists for one hard reason: `parallelproj` ships compiled kernels and is
only on conda-forge, and its `parallelproj_c.dll` lives in the env's `Library\bin`,
which is on `PATH` only in an **activated** conda shell. A bare interpreter fails
with `ImportError: Cannot find parallelproj c lib`.

Activate first — every command in this repo assumes it:

```powershell
# this machine (see docs/local-environment.md)
cmd /c "call C:\Users\hellwege\miniforge3\Scripts\activate.bat ctbeamstudio && python -m pytest -q -rs"
```

```bash
# POSIX / CI
conda activate ctbeamstudio
python -m pytest -q -rs
```

Create it from `environment.yml` (`conda env create -f environment.yml`), or use
`scripts/run_app.cmd`, which activates the env and warns if
`parallelproj`/`torch` are missing. Details: `docs/local-environment.md`,
`docs/INSTALLATION.md`.

## Commands
- App: `python -m streamlit run src/visualization/app.py --server.headless true --server.port 8501`
  (or simply `scripts/run_app.cmd`)
- Tests: `python -m pytest -q -rs` — the `-rs` flag is deliberate: it names any
  skip, so a skip is a visible decision rather than silent lost coverage.
- Lint (this exact order; canonical source `docs/LINTING.md`):
  1. `python -m flake8 . --ignore=F841,E501,E402,F541,F401,W503,E203`
  2. `python -m black .`
  3. `python -m isort .`

## Hard rules
- **Never run project code or tests outside `ctbeamstudio`.** A system interpreter
  silently skips the parallelproj tests instead of running them.
- **A skipped test is a defect.** The suite must report zero skips, so every test
  actually runs. If a dependency is missing, install it into `ctbeamstudio` (or the
  declared extras in `environment.yml`) — do not leave the skip in place. Skip
  guards exist only for environments outside this repo's control (CI installing
  a subset).
- NEVER commit data files (`.dcm`, `.ima`, `.npy`, `.npz`, …): gitignored, and the CI
  data-guard fails on them. AAPM data is external with citation duties (`docs/data.md`).
- **Commit only the files this session changed.** Stage named paths
  (`git add <file> …`), never `git add .` / `git add -A` / `git commit -a`:
  the tree may hold unrelated or half-finished user work that must not ride
  along. Check `git status --short` before staging and name every file (D-27).
- DICOM via `pydicom` only — no SimpleITK, no ITK (D-1).
- Streamlit pin: `>=1.37.0,<1.40.0` (`st.fragment` GA in 1.37; 1.40 removes
  `use_column_width`, ledger D-13).
- Do not add per-test `AppTest` runs (a starter is ~5+ s; history: T-81 reduced the
  suite 30 s → ~16-20 s by removing them). One module-scoped instance per test module.
- Backend code is Streamlit-free; keep it importable and testable without Streamlit.
- Current test counts live only in this file's Test bar section. Other docs say
  "full suite, zero skipped" and point here; historical counts in the ledger
  (`docs/plan.md`) stay as they are — they document past baselines.

## Test bar
- Baseline in `ctbeamstudio`: **454 passed, 0 skipped**, ~25–90 s depending on disk
  cache (T-92 + T-93 added 29 tests, T-94 to T-97 added 10, T-101 + T-102
  added 2, over the 301 baseline; 1 removed by dropping the correlation
  metric; 2 added for the scan z-offset; T-104 added 5; T-106 added 6
  (release-tag lockstep); T-108 added 1 (FP progress callback); T-110
  removed 10 and added 3 (in-canvas overlay toggle replaced by the
  3D-options checkbox); T-109 added 28 (14 queue, 12 actions, 2 UI smoke);
  T-01-01 added 1 (DICOM origin frame); T-08-02 added 2 (source z offset);
  T-11-01 added 4 (2 row-sinogram helpers, 2 UI smoke), 7 more for the
  capped, zoomable comparison views (height, PNG encoding, viewer HTML) and
  6 for the shared level/window (stack window, clipping, difference scale,
  session cache); T-08-01 added 4 (device-boundary conversion, no skips);
  T-11-02 added 1 (vectorized trajectory pinned to the scalar formulas);
  T-11-03 rewrote 2 smoke tests for the square comparison views
  (placeholder divs + injected stylesheet), no net change; T-11-04 added 1
  (FP run blocked with st.error when parallelproj is missing); T-11-07 added
  1 (queue window always visible, running item pinned at the top); T-11-08
  added 4 (sinogram level/window expander, collapsed by default); T-11-09
  added 2 (single center voxel: DICOM roundtrip to the world origin, detector
  centering within 1 px at 8 gantry angles); T-11-10 added 2 (Kugelwald:
  9 spheres, off-axis ring + z extremes, pinhole expectations within 1 px);
  T-11-11 added 1 (zoom persistence per comparison view slot, survives
  slider reruns); T-11-12 added 8 (native folder/file pickers: dialog
  wiring, headless None, cancel keeps path, Tk root lifecycle, UI
  callbacks); T-11-13 added 5 (demo phantom choice: per-phantom geometry +
  cache, clean measured sinogram for the geometry-check phantoms); T-11-14
  added 3 (grilling hardening: 72-view sweep + brute-force oracle +
  geometry-error sensitivity for Kugelwald, scatter/noise-path sanity,
  two-tier mm tolerances); T-13-07 added 8 (docs check: clean tree, broken
  link, stale/duplicate count, historical exemptions, escaped links, missing
  baseline, failing-run pattern); T-11-01 follow-up 3 added 3 (row sinogram
  default: centre row seeding in the index helpers); T-11-01 follow-up 4 added
  7 (stale-index fallback, difference level/window, axis labels)).
  The suite has also run with zero skips on the 8× RTX A6000 GPU env, including
  with `CUDA_VISIBLE_DEVICES=""`; the current count is the baseline above. When
  your task changes the suite profile, update the numbers here as part of done.
- No `slow` marker and no default deselection exist: a plain `pytest` run is the
  whole suite.
- `tests/unit/test_release_push.py` shells out to `bash` (Git Bash on Windows). When
  that `bash` is not on `PATH`, those four tests fail with `FileNotFoundError`
  instead of running.
- `AppTest` cannot fire `run_every` fragments or interactive modebar toggles —
  verify those in the browser and say so in the ledger status (precedent: T-83).

## Conventions
- `docs/plan.md` is English and stays English; new ledger tasks use its format
  (Goal / Files / Depends on / Implementation / Acceptance / Status).
- Task numbers are permanent: never renumber or reorder them, because they appear
  in code, tests, CI and specs. New tasks are numbered `T-<phase>-<nn>` (two-digit
  `nn`, starting at `01` per phase — e.g. the next Phase 11 task is `T-11-01`);
  legacy `T-01`–`T-110` stay unchanged and unstructured `T-111+` is no longer
  issued. File each new task under the phase of its theme (not at the end of the
  file). See `plan.md` § "Phasen, Themen und Nummernkreise".
- New documentation is English.
- Specs: `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`.
  Plans: `docs/superpowers/plans/YYYY-MM-DD-<topic>.md`.
- Workflow (brainstorm → spec → plan → implement) is handled by the superpowers
  plugin already active in sessions.

## Pointers
- `docs/LINTING.md` — lint order, ignore set, known-acceptable findings
- `docs/INSTALLATION.md` — setup details for all platforms
- `docs/local-environment.md` — this workstation's exact paths (Miniforge, env)
- `docs/data.md` — data access and citation rules
- `docs/geometry.md` — projection geometry definition
- `docs/plan.md` — task ledger, schedule, decision log
