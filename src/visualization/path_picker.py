"""Native folder/file picker dialogs for the locally-run app.

The app is started with ``scripts/run_app.cmd`` on the user's machine, so a
server-side dialog opens on the user's screen. Every call creates and
destroys its own hidden Tk root: Streamlit runs scripts in a non-main
thread, and a fresh root per call is the pattern that stays stable there.
The module is Streamlit-free; without a display (headless runs, CI) the
pickers return ``None`` instead of raising.
"""

import tkinter as tk
from tkinter import filedialog
from typing import Callable, Optional, Sequence, Tuple

# Measurement files the Sinogram loader understands (loaders/sinogram.py
# reads .npy and NIfTI; DICOM comes in as a folder, not a file).
MEASUREMENT_FILETYPES: Sequence[Tuple[str, str]] = [
    ("NumPy archive", "*.npy"),
    ("NIfTI", "*.nii *.nii.gz"),
    ("All files", "*.*"),
]


def _open_dialog(
    dialog: Callable[..., str],
    initial: str,
    title: str,
    filetypes: Optional[Sequence[Tuple[str, str]]] = None,
) -> Optional[str]:
    """Run one modal dialog behind a hidden, always-on-top Tk root.

    Returns the picked path, or ``None`` when the dialog is cancelled or
    no display is available. The root is destroyed in ``finally`` so a
    cancelled dialog cannot leave an invisible Tk instance behind.
    """
    try:
        root = tk.Tk()
    except tk.TclError:
        return None
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        if filetypes is None:
            picked = dialog(parent=root, initialdir=initial, title=title)
        else:
            picked = dialog(
                parent=root,
                initialdir=initial,
                title=title,
                filetypes=list(filetypes),
            )
        return picked or None
    finally:
        root.destroy()


def pick_folder(initial: str = "") -> Optional[str]:
    """Open a native folder picker; return the path or ``None``."""
    return _open_dialog(
        filedialog.askdirectory,
        initial,
        title="Select folder",
    )


def pick_measurement_file(initial: str = "") -> Optional[str]:
    """Open a native file picker filtered to measurement files."""
    return _open_dialog(
        filedialog.askopenfilename,
        initial,
        title="Select measurement file",
        filetypes=MEASUREMENT_FILETYPES,
    )
