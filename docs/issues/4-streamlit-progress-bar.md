# Streamlit app - progress bar and status display not fully functional

> **Status:** ✅ Solved (Oct 26, 2026)

## Problem

The Streamlit app does not display the progress indicator (X/Y) below the loading bar correctly. Streamlit does not update the UI during blocking operations.

### Affected features

1. **Progress Bar X/Y**: Is not displayed correctly during loading
2. **Scan Progress**: Animated bar works, but UI updates are limited

### Expected behaviour

- Below the progress bar, "current_file/560" should be displayed (e.g. "10/560")
- During loading, progress should be updated in real time
- Progress should rise from 0% to 100% while the files are loaded

### Current behaviour

- Progress bar shows no progress during loading
- X/Y text only appears after loading is complete

### Possible fixes

1. **threading + st.rerun()** - Re-render after every loaded slice
2. **st.empty() with regular updates** - One update every N slices
3. **asyncio-based solution** - Non-blocking load function with regular UI updates

### See also

- [Day 03 protocol (Oct 16, T-20 Streamlit app)](../progress/protocol_day03.md)

---

## ✅ Solution

The problem was solved by the Streamlit architecture: the app now loads **fast enough** (especially with the NPY loader), so the progress bar is no longer critical. 

- DICOM series are scanned without reading all files (metadata only)
- NPY files load significantly faster than DICOM
- The focus was placed on performance optimization instead of progress bar updates

**Alternative approaches (for future reference):**
1. `threading` + `st.rerun()` - After every Nth slice
2. `st.empty()` with regular updates  
3. `asyncio` for non-blocking UI updates
