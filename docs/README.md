# CTBeamStudio Documentation

Index of the Markdown documents in this repository. For task numbers, phases,
current status and decisions, use the authoritative
[`plan.md`](plan.md#phasen-themen-und-nummernkreise); this file lists locations
only, so completion markers cannot drift here.

## Repository root

| File | Purpose |
|------|---------|
| [`README.md`](../README.md) | Public entry point: purpose, quick start, workflow |
| [`AGENTS.md`](../AGENTS.md) | Agent rules: mandatory conda env, commands, hard rules, test bar |
| [`LINTING.md`](../LINTING.md) | Lint order (flake8 → black → isort) and project ignore set |
| [`INSTALLATION.md`](../INSTALLATION.md) | Docker, pip viewer-only and conda installation (parallelproj) |
| [`SECURITY.md`](../SECURITY.md) | Security policy |

## Core docs

| File | Purpose |
|------|---------|
| [`README.md`](README.md) | This index |
| [`plan.md`](plan.md) | Implementation plan and task ledger (German) |
| [`codebase-overview.md`](codebase-overview.md) | Module map: backend API, UI modules, test suite, local launchers |
| [`actions.md`](actions.md) | Per-session FIFO queue for long-running UI actions |
| [`data.md`](data.md) | AAPM Challenge data access and citation duties |
| [`geometry.md`](geometry.md) | Projection geometry definition and coordinate frames |
| [`local-environment.md`](local-environment.md) | This workstation: conda paths, activate/test/lint commands |
| [`testing-setup-hint.md`](testing-setup-hint.md) | Early testing setup notes (historical; `AGENTS.md` is authoritative) |
| [`versioning.md`](versioning.md) | Git/Docker tags, release procedure, registry immutability |
| [`audit-2026-11-13-findings.md`](audit-2026-11-13-findings.md) | Whole-repo audit: code, CUDA, data handling |
| [`audit-2026-11-27-docs-findings.md`](audit-2026-11-27-docs-findings.md) | Docs-only audit; supersedes the older one for docs topics |
| [`customer-docker-guide.md`](customer-docker-guide.md) | Operator guide for the published Docker image |
| [`public-release-cleanup.md`](public-release-cleanup.md) | Public-release cleanup checklist (historical) |
| [`demo-recording.md`](demo-recording.md) | Re-recording the demo GIF and narrated video |

## Issues

| File | Topic |
|------|-------|
| [`4-streamlit-progress-bar.md`](issues/4-streamlit-progress-bar.md) | Progress-bar display (solved) |
| [`slow-dicom-scanning.md`](issues/slow-dicom-scanning.md) | Slow DICOM directory scanning |

## Daily protocols

| File | Date / focus |
|------|--------------|
| [`plan_day01.md`](progress/plan_day01.md) | Detailed plan for Phase 0 (T-01 to T-04) |
| [`protocol_day01.md`](progress/protocol_day01.md) | Oct 14 — licence and hygiene |
| [`protocol_day02.md`](progress/protocol_day02.md) | Oct 15 — core volume and windowing |
| [`protocol_day03.md`](progress/protocol_day03.md) | Oct 16 — loaders and first app |
| [`protocol_day04.md`](progress/protocol_day04.md) | Oct 23 — series selection, fixtures |
| [`protocol_day05.md`](progress/protocol_day05.md) | Oct 26 — projection geometry |
| [`protocol_day06.md`](progress/protocol_day06.md) | Oct 27 — trajectory visualisation |

## Research

| File | Topic |
|------|-------|
| [`phantomless-geometry-calibration-helix-cbct.md`](research/phantomless-geometry-calibration-helix-cbct.md) | Phantomless geometry calibration (T-77 backlog) |

## Superpowers — designs (specs)

Status and implementation state are in [`plan.md`](plan.md).

| File | Topic |
|------|-------|
| [`2026-10-26-projection-geometry-design.md`](superpowers/specs/2026-10-26-projection-geometry-design.md) | Projection geometry model |
| [`2026-10-30-forward-projection-spec.md`](superpowers/specs/2026-10-30-forward-projection-spec.md) | Forward projection contract |
| [`2026-11-04-backend-restructure-design.md`](superpowers/specs/2026-11-04-backend-restructure-design.md) | Backend/UI split (D-9) |
| [`2026-11-04-sinogram-loader-design.md`](superpowers/specs/2026-11-04-sinogram-loader-design.md) | Sinogram loader |
| [`2026-11-09-background-startup-load-design.md`](superpowers/specs/2026-11-09-background-startup-load-design.md) | Background startup load |
| [`2026-11-09-viewer-layout-design.md`](superpowers/specs/2026-11-09-viewer-layout-design.md) | Viewer layout |
| [`2026-11-11-agent-context-and-skills-design.md`](superpowers/specs/2026-11-11-agent-context-and-skills-design.md) | Agent context and skills |
| [`2026-11-12-3d-view-real-world-origin-design.md`](superpowers/specs/2026-11-12-3d-view-real-world-origin-design.md) | 3D view at the real world origin |
| [`2026-11-12-dummy-measured-sinogram-design.md`](superpowers/specs/2026-11-12-dummy-measured-sinogram-design.md) | Dummy measured sinogram |
| [`2026-11-12-sinogram-lazy-subset-reads-design.md`](superpowers/specs/2026-11-12-sinogram-lazy-subset-reads-design.md) | Lazy subset reads for sinograms |
| [`2026-11-17-helix-fp-verification-design.md`](superpowers/specs/2026-11-17-helix-fp-verification-design.md) | Helix forward projection verification |
| [`2026-11-19-action-queue-design.md`](superpowers/specs/2026-11-19-action-queue-design.md) | Action queue |
| [`2026-11-19-gpu-forward-projection-design.md`](superpowers/specs/2026-11-19-gpu-forward-projection-design.md) | Device-independent CUDA projection |

## Superpowers — implementation plans

| File | Topic |
|------|-------|
| [`2026-10-15-tag2-volume-windowing.md`](superpowers/plans/2026-10-15-tag2-volume-windowing.md) | Windowing |
| [`2026-10-16-tag3-loaders.md`](superpowers/plans/2026-10-16-tag3-loaders.md) | DICOM/NPY loaders |
| [`2026-10-19-mpr-reslicing.md`](superpowers/plans/2026-10-19-mpr-reslicing.md) | MPR reslicing |
| [`2026-10-26-docker-self-deployment.md`](superpowers/plans/2026-10-26-docker-self-deployment.md) | Docker self-deployment |
| [`2026-10-26-projection-geometry-3d-visualization.md`](superpowers/plans/2026-10-26-projection-geometry-3d-visualization.md) | 3D trajectory visualisation |
| [`2026-10-26-projection-geometry-implementation.md`](superpowers/plans/2026-10-26-projection-geometry-implementation.md) | ProjectionGeometry implementation |
| [`2026-10-27-parallelproj-forward-projection.md`](superpowers/plans/2026-10-27-parallelproj-forward-projection.md) | parallelproj forward projection |
| [`2026-11-04-sinogram-loader.md`](superpowers/plans/2026-11-04-sinogram-loader.md) | Sinogram loader |
| [`2026-11-04-t63-conebeam-implementation.md`](superpowers/plans/2026-11-04-t63-conebeam-implementation.md) | Cone-beam implementation (T-63) |
| [`2026-11-09-background-startup-load.md`](superpowers/plans/2026-11-09-background-startup-load.md) | Background startup load |
| [`2026-11-09-viewer-layout-mpr-3d.md`](superpowers/plans/2026-11-09-viewer-layout-mpr-3d.md) | Viewer layout (MPR + 3D) |
| [`2026-11-11-sinogram-inspection-tab.md`](superpowers/plans/2026-11-11-sinogram-inspection-tab.md) | Sinogram inspection tab |
| [`2026-11-17-demo-gif-generation.md`](superpowers/plans/2026-11-17-demo-gif-generation.md) | Demo GIF generation |
| [`2026-11-17-demo-voiceover-video.md`](superpowers/plans/2026-11-17-demo-voiceover-video.md) | Narrated demo video |
| [`2026-11-17-docker-customer-delivery.md`](superpowers/plans/2026-11-17-docker-customer-delivery.md) | Customer Docker delivery |
| [`2026-11-17-docker-image-versioning.md`](superpowers/plans/2026-11-17-docker-image-versioning.md) | Docker image versioning |
| [`2026-11-17-helix-fp-verification.md`](superpowers/plans/2026-11-17-helix-fp-verification.md) | Helix FP verification |
| [`2026-11-19-action-queue.md`](superpowers/plans/2026-11-19-action-queue.md) | Action queue |
| [`2026-11-19-gpu-forward-projection.md`](superpowers/plans/2026-11-19-gpu-forward-projection.md) | Device-independent CUDA projection |
| [`2026-11-27-docs-audit-remediation.md`](superpowers/plans/2026-11-27-docs-audit-remediation.md) | Docs audit remediation |

## Status

Current phases, open tasks, shelved work and the research backlog are recorded
in [`plan.md`](plan.md#phasen-themen-und-nummernkreise).

## External links

- [AAPM Low-Dose CT Challenge 2016](https://www.aapm.org/grandchallenge/lowdosect/)
- [pydicom Documentation](https://pydicom.github.io/)
- [Streamlit Documentation](https://docs.streamlit.io/)
