# Day 04 Protocol — CTOrientationViewer
**Date:** Fri, 23.10.2026  
**Phase:** Phase 2 — App (day 6)

---

## 🎯 Goals

| Task | Description | Status |
|------|--------------|--------|
| T-21 | Series selection | ✅ |
| T-30 | Synthetic fixtures | ✅ |
| T-33 | Data validation script | ✅ |
| T-23 | 3D visualization (planning) | 📋 |

---

## ✅ Completed Tasks

### T-21 — Series selection

**Files:**
- `src/visualization/app.py`

**Features:**
- Sidebar lists found series with patient, description, slice count
- Format: `{patient_id} - {series_description} - {n_slices} slices`
- No dose class, no localizer flag

---

### T-30 — Synthetic fixtures

**Files:**
- `tests/conftest.py`

**Features:**
- `create_ct_dicom()` fixture creates synthetic CT DICOM files
- All required DICOM tags: ImagePositionPatient, ImageOrientationPatient, RescaleSlope/Intercept, SeriesDescription, etc.
- No binary data in the repo

---

### T-33 — Data validation script

**Files:**
- `scripts/check_aapm.py`

**Features:**
- Scans directory for DICOM series
- Tabular output: Patient ID, Series Description, Slices, Dose Class
- Exit 2 for missing directory or zero series
- Warning when all series are `unknown`

---

## 📋 T-23 planning — 3D visualization

### Detailed plan

| Subtask | Description | Dependency |
|---------|--------------|------------|
| T-23.1 | Library selection: PyVista vs Plotly | — |
| T-23.2 | Create `Volume3D` dataclass | T-10 |
| T-23.3 | 3D volume rendering (iso-surface or volume render, selectable) | T-23.1 |
| T-23.4 | DICOM coordinate system transformation | T-11 |
| T-23.5 | Visualize X-ray source & detector | T-23.4 |
| T-23.6 | Interaction: rotation/zoom | T-23.3 |
| T-23.7 | Integration into Streamlit app | T-20 |
| T-23.8 | Tests for volume3d.py | T-30 |

### Technical decisions

| Decision | Options | Favorite |
|----------|----------|---------|
| 3D library | PyVista, Plotly | PyVista (better VTK integration for volumes) |
| Volume representation | Dropdown menu: "Iso-Surface" (default), "Volume Rendering" | **Both selectable, default: iso-surface** |
| Coordinate system | Patient, slice, scanner | Patient (DICOM standard) |
| Detector positioning | Fixed SID, computed from gantry | Fixed SID (1000mm default) |

---

## 📋 Plan Updates

| Change | Details |
|--------|---------|
| T-21 done | Series selection in sidebar |
| T-30 done | Synthetic DICOM fixtures |
| T-33 done | check_aapm.py script |
| T-23 detailed plan | 8 subtasks with dependencies documented |

---

## 🚀 Next Steps

1. **T-23.1** — Make library selection (PyVista vs Plotly)
2. **T-40** — Dockerfile
3. **T-41** — CI/CD pipeline
4. **T-42** — Update README

---

## Notes

- All open Phase 2 tasks were completed today
- T-23 is optional but a detailed plan is available
- The project is now functional with MPR views, windowing, DICOM/NPY loaders
