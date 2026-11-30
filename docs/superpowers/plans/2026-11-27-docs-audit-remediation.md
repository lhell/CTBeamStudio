# Docs Audit Remediation Plan — 2026-11-27

**Status:** done — T-13-01 … T-13-08 (Nov 30, 2026); live status in `docs/plan.md`
**Source:** docs-only audit of 2026-11-27 (F1–F12 / R1–R11, overall C+); local only, not part of the repo
**Ledger:** `docs/plan.md`, Phase 13 (`T-13-01` … `T-13-08`)
**Audience:** the external researcher landing on `github.com/lhell/CTBeamStudio`

## Purpose

The 2026-11-27 audit produced 12 findings (F1–F12) and 11 recommendations
(R1–R11), but deliberately did not change anything. Its own instruction is to
lift the recommendations into `docs/plan.md` as ledger tasks. This document is
the implementation plan for that work; the ledger carries the task status and
is the single bookkeeping location (per the 2026-11-13 audit convention).

The audit supersedes `docs/audit-2026-11-13-findings.md` **for docs topics
only**. The code/CUDA findings in the older audit remain outside this plan.

## Priority and sequencing

| Wave | Ledger task | Covers | Priority | Why now |
|---|---|---|---|---|
| 1 | T-13-01 | R1, R2, R3 | P0 | Step one of installation fails; a broken env is told to rebuild a known-broken env; fix status contradicts itself |
| 2 | T-13-02 | R4, F12 | P1 | Four different test counts in circulation; "single source of truth" is not true |
| 2 | T-13-03 | R5 | P1 | Public release docs are frozen before v1.0.0 while the release actually happened |
| 3 | T-13-04 | R6 | P2 | The only docs index names files that do not exist and omits most docs |
| 3 | T-13-05 | R7, R8 | P2 | Dead links and pre-restructure loader paths send readers nowhere |
| 4 | T-13-06 | R10 | P3 | Orphans, a nonexistent mkdocs, and uncovered modules/tests |
| 4 | T-13-07 | R11 | P3 | Stop the drift mechanically, not by the next audit |
| — | T-13-08 | R9 | deferred | Maintainer explicitly wants English docs eventually; deliberately not executed in the audit |

Waves are ordering, not hard dependencies. T-13-07 depends on T-13-02 and
T-13-04 because it automates the conventions those two establish.

## Task catalogue

### T-13-01 — Fix the Installation Path (P0)

- **Files:** `INSTALLATION.md`, `pyproject.toml`
- **Steps:**
  1. `INSTALLATION.md:89` and `:505`: `git clone https://github.com/lhell/CTBeamStudio.git`,
     and update the `cd` target at `:90`/`:506` and `:403`.
  2. `pyproject.toml:60-62`: replace `your-org/CTOrientationViewer` project URLs
     with `lhell/CTBeamStudio` (same pass, although outside the audit's `.md` scope).
  3. `INSTALLATION.md:381`: remove the `parallelproj=1.3.*=*py311*` troubleshooting
     advice; align every quoted pin with `environment.yml` (`parallelproj=1.10.*`,
     Python 3.11) and with the "don't do this" warning at `:235`.
  4. `INSTALLATION.md:226` and `:388-399`: replace "until T-08-01 is implemented" /
     "wait for T-08-01" with the fixed-and-verified wording already at `:244-259`.
- **Acceptance:** no live clone instruction mentions `CTOrientationViewer`; a fresh
  clone of the URL from a temp directory succeeds; no line recommends a pin that
  another line declares broken; `grep -n "T-08-01" INSTALLATION.md` shows no
  pending/wait wording.

### T-13-02 — Single-Source the Test Count (P1)

- **Files:** `README.md`, `INSTALLATION.md`, `docs/local-environment.md`,
  `AGENTS.md`, `docs/plan.md`
- **Steps:**
  1. Replace concrete counts at `README.md:63`, `INSTALLATION.md:10,114,246,256,344`
     and `docs/local-environment.md:31` with a pointer to the baseline in `AGENTS.md`
     ("full suite, zero skips — current count in AGENTS.md"). If a number is kept,
     it must be the current validated baseline, not a historical one.
  2. Fix `AGENTS.md:117`: the GPU sentence says "the same 398" while its own CPU
     baseline at `:91` is 436. Either use 436 or point to the baseline section.
  3. Add a hard rule to `AGENTS.md`: concrete current test counts live only there;
     other docs link/point to it.
  4. Bump `docs/plan.md` header `Stand:` to the edit date (F12) in the same commit.
- **Acceptance:** no two `.md` files state different current-count numbers; the
  AGENTS.md GPU sentence matches its CPU baseline; the hard rule exists; the
  header date matches the file's newest entry.

### T-13-03 — Synchronize the Release State (P1)

- **Files:** `docs/versioning.md`, `docs/customer-docker-guide.md`, `README.md`
- **Steps:**
  1. `docs/versioning.md:204-215` (§9): replace "Git release tags: none" /
     "Published images: none" with the real v1.0.0 state (tag `v1.0.0`, image
     `ghcr.io/lhell/ctbeamstudio:1.0.0`, digest `sha256:c62b760c…` per T-106).
  2. `docs/versioning.md:244` (§10): remove the "first real run; until then" framing.
  3. `docs/customer-docker-guide.md:30`: state that the publish job exists
     (T-105/T-106 ran) instead of pointing to T-105 as future work.
  4. Cross-check the README `docker pull` tag against the latest release tag.
- **Acceptance:** no doc claims the release or publish job is missing; the state
  table and README tag agree with `docs/plan.md` T-106.

### T-13-04 — Rebuild the Docs Index (P2)

- **Files:** `docs/README.md`
- **Steps:**
  1. Replace the stale "T-01 to T-107" range at `:53` with a pointer to `plan.md`
     so it cannot drift again.
  2. Fix underscore→hyphen filenames at `:33-44` and `:87-107` (match disk exactly).
  3. Add the omitted core docs: `actions.md`, both audit files,
     `customer-docker-guide.md`, `public-release-cleanup.md`,
     `issues/slow-dicom-scanning.md`.
  4. Complete the specs/plans listing (1 of 15 specs and 8 of 20 plans are listed).
  5. Clear the "🔄 In Progress" marker on the parallelproj plan (T-63 is done);
     check every status marker against the ledger.
- **Acceptance:** every filename in the index exists on disk with exact spelling;
  every core doc under `docs/` appears; no progress marker contradicts the ledger.

### T-13-05 — Broken References and Old Loader Paths (P2)

- **Files:** `docs/issues/4-streamlit-progress-bar.md`,
  `docs/audit-2026-11-13-findings.md`, `docs/issues/slow-dicom-scanning.md`,
  `docs/public-release-cleanup.md`
- **Steps:**
  1. `docs/issues/4-streamlit-progress-bar.md:33`: point to a real file or mark
     `docs/progress/2026-10-16-streamlit-app.md` as removed.
  2. `docs/audit-2026-11-13-findings.md:42-43`: annotate `ctbeam_handoff.json`
     and `ctbeam_gpu_install_report.md` as external artifacts, or link real paths.
  3. `docs/issues/slow-dicom-scanning.md:19` and `docs/public-release-cleanup.md:11-12`:
     `src/visualization/loaders/…` → `src/backend/loaders/…` (D-9, 2026-11-04).
- **Acceptance:** every relative link between repo `.md` files resolves;
  `grep -rn "src/visualization/loaders" docs/` returns nothing outside clearly
  dated historical notes.

### T-13-06 — Orphans, mkdocs Note, Coverage Gaps (P3)

- **Files:** `docs/README.md`, `INSTALLATION.md`, new overview page(s)
- **Steps:**
  1. Link each of the eight orphaned docs from the index or move it to `archive/`
     (F9 list in the audit).
  2. Delete the `pip install mkdocs` suggestion at `INSTALLATION.md:494`, or add
     `mkdocs.yml`. Preferred: delete, since no site generator exists.
  3. Add a short module/test-suite overview covering the nine undocumented
     visualization modules, the backend API and the 37-file test suite (F11).
  4. Document the CI lint scope (`--select=E9,F63,F7,F82`) versus the local
     `--ignore=F841,E501,…` set, and reference `scripts/run-local.ps1`/`.bat`.
- **Acceptance:** no orphan docs; grep for mkdocs is consistent with reality;
  each F11 gap has a home.

### T-13-07 — CI Consistency Check for Docs (P3)

- **Files:** `.github/workflows/ci.yml`, new check under `scripts/`
- **Depends on:** T-13-02, T-13-04
- **Steps:**
  1. Add a docs check that resolves every relative `.md` link in the repo.
  2. Add a check that no two `.md` files claim different current test counts
     (single-source rule from T-13-02).
  3. Run it in the existing lint/test job; keep the suite at zero skips.
- **Acceptance:** CI fails on a broken docs link and on a stale duplicate count;
  the next drift incident is caught by CI rather than by an audit.

### T-13-08 — German Docs to English (done)

- **Files:** `docs/plan.md`, `AGENTS.md`, `docs/data.md`,
  `docs/testing-setup-hint.md`, `docs/issues/`, `docs/progress/`, `docs/research/`
- **Status:** executed 2026-11-30 after the maintainer explicitly approved the
  translation. The `docs/plan.md` ledger and all dated German docs are now
  English; `AGENTS.md` conventions were updated. Live status in `docs/plan.md`.
- **Acceptance:** no German remains in `docs/*.md`; AGENTS.md
  conventions updated; existing T-/D-numbers unchanged (they are permanent).

## Explicit non-goals

- No code, tests, CI or release changes — this is docs remediation only.
- No changes to the audit files (the ledger is the single status location).
- The German→English translation was a non-goal of the *original* round;
  T-13-08 was executed separately on explicit maintainer approval (2026-11-30).
- No commit: stage only files changed by this work, never `git add .` (D-27).
  The working tree already holds unrelated modified tests and untracked files.

## Verification at done

Run from the repository root in the mandatory conda env:

```powershell
cmd /c "call C:\Users\hellwege\miniforge3\Scripts\activate.bat ct-viewer && python -m pytest -q -rs"
```

Expected: 447 passed, 0 skipped (or the then-current AGENTS.md baseline), and the
same number quoted in AGENTS.md only. Then the canonical lint order:

```powershell
python -m flake8 . --ignore=F841,E501,E402,F541,F401,W503,E203
python -m black .
python -m isort .
```

Docs-specific checks: `grep` for the old clone URL, `your-org`, `mkdocs`,
`src/visualization/loaders` and conflicting test counts; fresh `git clone` of the
documented URL into a temp directory; every index filename checked against disk.
