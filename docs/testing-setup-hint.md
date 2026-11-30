# Testing Setup Notes

## Structure

```
tests/
├── conftest.py           # pytest config with sys.path setup
├── test_phantom.py       # Top-level tests
└── unit/                 # Unit tests (NOT "visualization"!)
    ├── test_dicom_loader.py
    ├── test_volume.py
    └── test_windowing.py
```

## Important

- **Never** name a test folder `tests/visualization`!
- pytest treats `tests/X/` as package `X`
- `tests/visualization` is imported as `visualization.test_xxx`
- → Conflict with `src/visualization`!

## conftest.py (CRITICAL!)

```python
"""Pytest configuration for tests."""

import sys
from pathlib import Path

# Remove tests/ from sys.path - it shadows src/
test_dir = str(Path(__file__).parent.resolve())
if test_dir in sys.path:
    sys.path.remove(test_dir)

# Add src/
src_path = str((Path(__file__).parent.parent / "src").resolve())
if src_path not in sys.path:
    sys.path.insert(0, src_path)
```

## Why Is This Necessary?

- pytest automatically adds `tests/` to the Python path
- `tests/` at position 0 shadows everything else!
- `from visualization import X` would look in `tests/visualization/` first
- Fix: remove `tests/`, insert `src/` at position 0

## pyproject.toml

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
# Do NOT use pythonpath - handled by conftest.py
```

## Import in Tests

```python
from visualization.volume import Volume  # NOT: from src.visualization...
```
