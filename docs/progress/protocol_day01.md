# Day 01 Protocol — CTOrientationViewer
**Date:** Wed, 14.10.2026  
**Phase:** Phase 0 — License & hygiene

---

## 🎯 Goals

| Task | Description | Status |
|------|--------------|--------|
| T-01 | Create license files | ✅ |
| T-02 | Check Git history for patient data | ✅ |
| T-03 | Implement data guards | ✅ |
| T-04 | Data documentation | ✅ |

---

## ✅ Completed Tasks

### T-01 — License files

| File | Created |
|-------|----------|
| `LICENSE` | ✅ MIT License |
| `NOTICE` | ✅ Third-party licenses (pydicom, numpy, streamlit, pylibjpeg) |
| `SECURITY.md` | ✅ Security Policy |

### T-02 — Git history

- **Command executed:**
  ```bash
  git log --all --diff-filter=A --name-only | Select-String -Pattern "\.(dcm|npy|ckpt)$"
  git log --all --diff-filter=A --name-only | Select-String -Pattern "\.env$"
  ```
- **Result:** No patient data in the Git history ✅

### T-03 — Data guards

| File | Status | Addition |
|-------|--------|-----------|
| `.gitignore` | ✅ Update | `.dcm`, `.ima`, `.npy`, data/, etc. |
| `.dockerignore` | ✅ Create | Block data + secrets |
| `Dockerfile` | ✅ Create | Build guard integrated |
| `.github/workflows/ci.yml` | ✅ Create | Data guard job |

**Note:** `.ima` extension added to all guards (for GE DICOM)

### T-04 — Data documentation

| File | Created |
|-------|----------|
| `docs/data.md` | ✅ Incl. IMA, generic DICOM |
| `CITATION.cff` | ✅ |
| `configs/datasets/aapm_ldct2016.yaml` | ✅ |

---

## 📦 Additional Deliverables

| File | Description |
|-------|--------------|
| `pyproject.toml` | Project configuration (Python ≥3.11) |
| `requirements.txt` | ❌ Deleted (now in pyproject.toml) |
| `requirements-dev.txt` | ❌ Deleted (now in pyproject.toml) |
| `README.md` | Complete project documentation |
| `.github/workflows/ci.yml` | CI pipeline |
| `Dockerfile` | Container with build guard |

---

## 📋 Plan Updates

| Change | Details |
|--------|---------|
| **T-23 (new)** | 3D visualization with source/detector |
| **T-43 (new)** | Requirements (pyproject.toml) |
| **T-44 (new)** | Deployment (GHCR/Streamlit Cloud) |
| **T-23 (old)** | ❌ Removed (full/low-dose comparison) |
| **Schedule** | No weekends, Mon–Fri only |

### New schedule

| Day | Date | Tasks |
|-----|-------|-------|
| 1 | Wed, 14.10. | T-01 to T-04 ✅ |
| 2 | Thu, 15.10. | T-10, T-13 |
| 3 | Fri, 16.10. | T-11, T-12 |
| 4 | Mon, 19.10. | T-14, T-20 |
| 5 | Tue, 20.10. | T-21, T-22, T-23, T-30 – T-33 |
| 6 | Wed, 21.10. | T-40, T-41, T-42, T-43 |
| 7 | Thu, 22.10. | T-44 (optional) |

---

## 📦 pyproject.toml — Benefits

| Benefit | Description |
|---------|--------------|
| **Single Source of Truth** | Dependencies in one place only (pyproject.toml) |
| **Editable Install** | `pip install -e .` — changes take effect immediately |
| **Optional Dependencies** | `pip install -e ".[dev]"` for tests/linting |
| **Standard** | Modern Python standard (PEP 517/518) |
| **Tool Configuration** | pytest, black, isort, mypy integrated directly |
| **Docker** | `pip install -e /app/` in the Dockerfile |

### Migration to pyproject.toml

- `requirements.txt` + `requirements-dev.txt` → **deleted**
- `Dockerfile` updated: now uses `pip install -e .`
- `README.md` updated: `pip install -e .` instead of `-r requirements.txt`

---

## 🔧 Tech Stack

- **Python:** ≥3.11
- **Core:** pydicom, numpy
- **UI:** Streamlit
- **3D:** PyVista, Plotly
- **Dev:** pytest, black, isort, flake8, mypy

---

## 📁 Final File Structure

```
CTOrientationViewer/
├── .github/workflows/ci.yml
├── configs/datasets/aapm_ldct2016.yaml
├── docs/
│   ├── data.md
│   └── plan.md
├── src/                    # (future)
├── tests/                  # (future)
├── .gitignore
├── .dockerignore
├── CITATION.cff
├── Dockerfile
├── LICENSE
├── NOTICE
├── README.md
├── SECURITY.md
├── pyproject.toml
└── app.py                  # (future)
```

---

## 🚀 Next Steps (Day 02)

1. **T-10** — Volume dataclass (`src/visualization/volume.py`)
2. **T-13** — Windowing (`src/visualization/windowing.py`)

---

## Notes

- IMA data path for tests: `O:\imageDataCT\Laura\data_lowDose_aapm\1mm B30-selected\full_1mm\L067\full_1mm`
- Gantry tilt is not supported for now (AAPM data has none)
- No data in the repo/image — only phantom + synthetic fixtures
