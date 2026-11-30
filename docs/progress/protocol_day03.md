# Day 03 Protocol — CTOrientationViewer
**Date:** Fri, 16.10.2026  
**Phase:** Phase 1 — Core (day 3)

---

## 🎯 Goals

| Task | Description | Status |
|------|--------------|--------|
| T-11 | DICOM loader | ✅ |
| T-12 | NPY loader | ✅ |
| T-20 | Streamlit app | ✅ |
| T-22 | Demo phantom | ✅ |
| T-31 | Loader tests | ✅ |

---

## ✅ Completed Tasks

### T-11 — DICOM loader

**Files:**
- `src/visualization/loaders/dicom.py`
- `tests/unit/test_dicom_loader.py`

**Features:**
- `scan_series(root)` → groups by SeriesInstanceUID
- `load_dicom_series(files)` → volume in HU
- Sorting via ImagePositionPatient + ImageOrientationPatient
- HU conversion via RescaleSlope/RescaleIntercept
- Inconsistent spacing (>1%) → ValueError
- Gantry tilt → warning (no abort)
- `classify_dose()` detects full/half/quarter dose
- Auto-detection: HU vs 1/mm based on dtype and value range

### T-12 — NPY loader

**Files:**
- `src/visualization/loaders/npy.py`
- `tests/unit/test_npy_loader.py` (22 tests)

**Features:**
- `load_npy(path)` — loads a single .npy (2D or 3D)
- `scan_npy_folder(root)` — finds .npy files, sorts numerically
- `load_npy_series(files)` — stacks multiple 2D/3D files
- Auto-detection: HU vs 1/mm based on dtype and value range
- dtype preservation for HU (slope=1, intercept=-1024) and identity (slope=1, intercept=0)
- Optional `unit` and `spacing` parameters

**Tests:**
- 2D array support (treated as a single slice)
- Folder scan with numeric sorting
- Series loading for 2D and 3D arrays
- Unit detection and forced unit
- Error handling (wrong extension, wrong dimensions)

### pytest import problem (fix)

**Problem:** pytest could not import modules (`ModuleNotFoundError: No module named 'visualization.windowing'`)

**Cause:** pytest automatically adds `tests/` to the Python path, which shadows `src/visualization/`.

**Fix in `tests/conftest.py`:**
```python
import sys
from pathlib import Path

# Remove tests/ from sys.path — it shadows src/
test_dir = str(Path(__file__).parent.resolve())
if test_dir in sys.path:
    sys.path.remove(test_dir)

# Add src/
src_path = str((Path(__file__).parent.parent / "src").resolve())
if src_path not in sys.path:
    sys.path.insert(0, src_path)
```

---

## 📋 Plan Updates

| Change | Details |
|--------|---------|
| T-11 extended | Auto-detection HU/1/mm added |
| T-12 created | Completely new loader with 2D/3D support |
| T-31 done | Tests for DICOM and NPY present |
| pytest conftest | Import path fix documented |

---

## 🚀 Next Steps (Day 04)

1. **T-14** — Reslicing / MPR
2. **T-21** — Series selection
3. **T-23** — 3D visualization

---

## Notes

- Auto-detection works via `_detect_unit()` from dtype and value range
- int16 with values > 100 → HU
- float32 with values 0-10 → 1/mm
- NPY loader now also supports folders with multiple 2D slices (like DICOM)
