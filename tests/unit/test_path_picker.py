"""Tests for the native path picker (T-11-12) and its UI callbacks.

No real dialog ever opens: the Tk root is faked (or made to fail like a
headless machine) and the pickers behind the on_click callbacks are
monkeypatched. The callbacks only read/write `st.session_state`, which
works in bare mode.
"""

import tkinter as tk

import pytest
import streamlit as st

from visualization import path_picker, projection_panel, sidebar


class _FakeRoot:
    """Stands in for tk.Tk; records the lifecycle calls."""

    def __init__(self, events):
        self._events = events

    def withdraw(self):
        self._events.append("withdraw")

    def attributes(self, key, value):
        self._events.append(("topmost", value))

    def destroy(self):
        self._events.append("destroy")


def _patch_tk_root(monkeypatch, events):
    monkeypatch.setattr(path_picker.tk, "Tk", lambda: _FakeRoot(events))


def test_pick_folder_opens_directory_dialog_and_returns_path(monkeypatch):
    """The folder picker runs askdirectory with the initial dir and no
    filetypes, and propagates the picked path."""
    events = []
    _patch_tk_root(monkeypatch, events)
    seen = {}

    def fake_askdirectory(**kwargs):
        seen.update(kwargs)
        return r"C:\data\dicom"

    monkeypatch.setattr(path_picker.filedialog, "askdirectory", fake_askdirectory)

    assert path_picker.pick_folder(r"C:\old") == r"C:\data\dicom"
    assert seen["initialdir"] == r"C:\old"
    assert seen["title"] == "Select folder"
    assert "filetypes" not in seen
    assert events[-1] == "destroy"


def test_pick_measurement_file_passes_filetypes(monkeypatch):
    """The measurement picker filters to .npy / .nii(.gz) and forwards the
    picked file path."""
    events = []
    _patch_tk_root(monkeypatch, events)
    seen = {}

    def fake_askopenfilename(**kwargs):
        seen.update(kwargs)
        return r"C:\data\sino.npy"

    monkeypatch.setattr(path_picker.filedialog, "askopenfilename", fake_askopenfilename)

    assert path_picker.pick_measurement_file() == r"C:\data\sino.npy"
    assert seen["filetypes"] == list(path_picker.MEASUREMENT_FILETYPES)
    patterns = " ".join(p for _, p in seen["filetypes"])
    assert "*.npy" in patterns and "*.nii.gz" in patterns
    assert events[-1] == "destroy"


def test_open_dialog_returns_none_when_headless(monkeypatch):
    """Without a display (CI, headless server) the picker returns None
    instead of raising."""

    def raise_tcl_error():
        raise tk.TclError("no display name and no $DISPLAY environment variable")

    monkeypatch.setattr(path_picker.tk, "Tk", raise_tcl_error)
    assert path_picker._open_dialog(lambda **k: r"C:\x", "", "Title") is None


def test_open_dialog_returns_none_and_destroys_root_on_cancel(monkeypatch):
    """An empty dialog result (cancel) maps to None, and the hidden root
    is always destroyed."""
    events = []
    _patch_tk_root(monkeypatch, events)

    assert path_picker._open_dialog(lambda **k: "", "", "Title") is None
    assert events == ["withdraw", ("topmost", True), "destroy"]


def test_browse_dicom_callback_stores_picked_folder(monkeypatch):
    """The Image-expander button writes the picked folder into the text
    field's session state, seeding the dialog with the current path."""
    seen = {}

    def fake_pick_folder(initial=""):
        seen["initial"] = initial
        return r"C:\picked"

    monkeypatch.setattr(path_picker, "pick_folder", fake_pick_folder)
    st.session_state["data_path"] = r"C:\current"

    sidebar._browse_dicom_folder()

    assert st.session_state["data_path"] == r"C:\picked"
    assert seen["initial"] == r"C:\current"


def test_browse_dicom_callback_keeps_path_when_cancelled(monkeypatch):
    """A cancelled dialog (None) must not clear the hand-typed path."""
    monkeypatch.setattr(path_picker, "pick_folder", lambda initial="": None)
    st.session_state["data_path"] = r"C:\typed"

    sidebar._browse_dicom_folder()

    assert st.session_state["data_path"] == r"C:\typed"


def test_browse_measurement_callbacks_store_picked_folder(monkeypatch):
    """The Measurements 📁 Folder button writes into `sinogram_path`,
    seeding the dialog with the current path."""
    seen = {}

    def fake_pick_folder(initial=""):
        seen["initial"] = initial
        return r"C:\projections"

    monkeypatch.setattr(path_picker, "pick_folder", fake_pick_folder)
    st.session_state["sinogram_path"] = r"C:\old"

    projection_panel._browse_measurement_folder()

    assert st.session_state["sinogram_path"] == r"C:\projections"
    assert seen["initial"] == r"C:\old"


def test_browse_measurement_file_callback_uses_file_picker(monkeypatch):
    """The Measurements 📄 File button goes through the measurement file
    picker (.npy/.nii filter), not the folder picker."""
    monkeypatch.setattr(
        path_picker, "pick_measurement_file", lambda initial="": r"C:\sino.npy"
    )
    st.session_state["sinogram_path"] = ""

    projection_panel._browse_measurement_file()

    assert st.session_state["sinogram_path"] == r"C:\sino.npy"


@pytest.fixture(autouse=True)
def _clean_session_state():
    """Remove the picker keys again so other test modules start clean."""
    yield
    for key in ("data_path", "sinogram_path"):
        st.session_state.pop(key, None)
