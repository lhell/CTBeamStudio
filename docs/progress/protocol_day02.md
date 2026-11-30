# Day 02 Protocol — CTOrientationViewer ✅ (Completed)
**Date:** Thu, 15.10.2026  
**Phase:** Phase 1 — Core (day 2)

---

## 🎯 Goals

| Task | Description | Status |
|------|--------------|--------|
| T-10 | Volume dataclass | ✅ |
| T-13 | Windowing | ✅ |

---

## ✅ Completed Tasks

### T-10 — Volume Dataclass

**Files:**
- `src/visualization/volume.py` — Volume dataclass with validation
- `src/visualization/__init__.py` — Exports
- `tests/visualization/test_volume.py` — 10 tests

**Features:**
- 2D and 3D arrays supported
- dtype: int16, uint16, float32
- Spacing/origin validation (length, positive values, finiteness)
- Negative values allowed (HU for air = -1000)
- Unit-agnostic: Volume makes no assumptions about units

**Design decisions:**
- Negative clipping removed (CT HU can be negative)
- Loaders are responsible for correct conversion
- `meta["unit"]` can store the unit ("HU", "1/mm", "1/cm")

### T-13 — Windowing

**Files:**
- `src/visualization/windowing.py` — Windowing functions
- `tests/visualization/test_windowing.py` — 7 tests

**Features:**
- `apply_window(array, center, width)` → uint8 [0, 255]
- `apply_window_with_preset(array, window)` — preset name or tuple
- Presets: lung (-600/1500), abdomen (40/400), bone (400/1800), brain (40/80)
- Rounding for exact window boundaries

---

## 🔬 AAPM data analysis (incidental finding)

**Path analyzed:** `O:\imageDataCT\Laura\data_lowDose_aapm\1mm B30-selected\full_1mm\L067\full_1mm`

**Result:**
- 560 IMA files (GE DICOM)
- 512 × 512 Pixel
- Raw: uint16 (0 to ~2666)
- HU after RescaleSlope=1, intercept=-1024: -1024 to ~1642

**Important:** These data are already reconstructed slice images, not sinograms.

---

## 📋 Plan Updates

| Change | Details |
|--------|---------|
| T-10 extended | 2D allowed, uint16 allowed, negative values allowed |
| T-13 extended | `apply_window_with_preset` with preset name or tuple |

---

## 🚀 Next Steps (Day 03)

1. **T-11** — DICOM loader
2. **T-12** — NPY loader
3. **T-20** — Streamlit app
4. **T-22** — Demo phantom

---

## Notes

- Volume is unit-agnostic — conversion (HU, attenuation) happens in the loaders
- Negative values are correct for CT (air = -1000 HU)
- Windowing rounds results for exact boundaries
