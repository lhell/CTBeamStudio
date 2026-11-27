"""Sidebar controls for CTBeamStudio."""

import uuid
from pathlib import Path

import streamlit as st

from backend.loaders.dicom import scan_series
from visualization import action_queue, path_picker
from visualization.actions import (
    enqueue_series,
    render_developer_options,
    session_token,
)
from visualization.background_load import reset_job
from visualization.geometry_cache import (
    clear_cached_geometry,
    default_geometry,
)
from visualization.projection_panel import (
    clear_geometry_edit_state,
    render_measurement_sidebar,
)
from visualization.volume_cache import (
    KIND_DEMO,
    load_last_session,
    load_volume_cached,
    save_last_demo,
)


def _series_stub(description: str, patient_id: str, n_slices: int):
    """Minimal stand-in for a DICOM series description."""
    return type(
        "S",
        (),
        {
            "series_description": description,
            "patient_id": patient_id,
            "n_slices": n_slices,
        },
    )()


def render_sidebar():
    """Render the sidebar with data loading controls.

    The geometry controls live in the tabs: the projection count in the
    Geometry tab, the 3D overlay options in the Viewer tab.

    Returns:
        tuple: (volume, projection_geometry)
    """
    st.sidebar.title("🏥 CTBeamStudio")

    if st.sidebar.button("🗑️ Clear Cache"):
        # The job registry lives outside session state, so a finished or failed
        # startup job must be dropped explicitly: otherwise the next start would
        # silently no-op and the viewer would stay empty. Read the name before
        # the session-state wipe below removes its token.
        reset_job(startup_job_name())
        # The action registry also lives outside session state and must be
        # dropped with the same click, before the token below is wiped.
        queue_session = session_token()
        st.session_state.pop("_action_queue_signature", None)
        action_queue.reset_queue(queue_session)
        # Clear session state. The app then renders its empty state, exactly as
        # on a fresh start: nothing is auto-loaded.
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        # Clear Streamlit cache
        st.cache_data.clear()
        # Clear cache files
        from visualization.volume_cache import clear_last_loaded

        clear_last_loaded()
        clear_cached_geometry()
        st.rerun()

    volume, projection_geometry = _render_image_section()

    projection_geometry = _ensure_geometry(projection_geometry)

    # Measurements loader (sinogram / projection data)
    render_measurement_sidebar()

    render_developer_options(session_token())

    return volume, projection_geometry


def _browse_dicom_folder() -> None:
    """on_click handler: store the natively picked folder in `data_path`.

    Click callbacks run before the widgets instantiate, so writing the
    text field's session-state key here is safe; a cancelled dialog
    (None) must keep the hand-typed path untouched.
    """
    picked = path_picker.pick_folder(initial=st.session_state.get("data_path") or "")
    if picked:
        st.session_state["data_path"] = picked


def _render_image_section():
    """Render the image/DICOM loading section as a collapsible block.

    Returns:
        tuple: (volume, projection_geometry)
    """
    volume = st.session_state.get("volume")
    projection_geometry = st.session_state.get("projection_geometry")

    with st.sidebar.expander("Image", expanded=True):
        # DICOM folder path
        data_path = st.text_input(
            "DICOM Folder",
            placeholder=r"Your DICOM folder...",
            key="data_path",
        )
        # Native folder picker (T-11-12): the picked folder lands in the
        # text field's session state, so the auto-scan below treats it
        # exactly like a hand-typed path.
        st.button(
            "📂 Browse…",
            key="browse_data_path",
            on_click=_browse_dicom_folder,
            use_container_width=True,
            help=(
                "Opens a native folder picker on the machine running this "
                "app (local single-user use)."
            ),
        )

        # Initialize session state for series list
        if "series_list" not in st.session_state:
            st.session_state["series_list"] = []
        if "last_scanned_path" not in st.session_state:
            st.session_state["last_scanned_path"] = ""

        # Initial data loading happens in the background (see
        # visualization.background_load), started from app.main() once the
        # shell has been rendered. Loading it here would block the first paint.

        if data_path and Path(data_path).exists():
            # Auto-scan when path changes (Enter key)
            if data_path != st.session_state.get("last_scanned_path"):
                st.session_state["last_scanned_path"] = data_path
                try:
                    with st.spinner("Scanning for DICOM series..."):
                        st.session_state["series_list"] = scan_series(Path(data_path))
                except ValueError as e:
                    if "No DICOM files found" in str(e):
                        st.warning(
                            f"⚠️ No DICOM files found in the selected folder.\n\n"
                            f"**Supported formats:** `.dcm`, `.ima`\n\n"
                            f"**Tip:** Make sure the folder contains DICOM files directly, "
                            f"not just subdirectories."
                        )
                        st.session_state["series_list"] = []
                    else:
                        raise

            series_list = st.session_state.get("series_list") or []
            if series_list:
                series_options = [
                    f"{s.patient_id} - {s.series_description or 'Unknown'} - "
                    f"{s.n_slices} slices"
                    for s in series_list
                ]
                selected_idx = st.selectbox(
                    "Select Series",
                    range(len(series_options)),
                    format_func=lambda i: series_options[i],
                )
                selected_series = series_list[selected_idx]

                # Use n_slices from selected series
                file_count = selected_series.n_slices
                slice_option = st.radio(
                    "Slices to load:",
                    ["All slices", "Custom number"],
                    key="slice_option",
                )
                n_slices = None
                if slice_option == "Custom number":
                    n_slices = st.number_input(
                        f"Number of slices (max {file_count})",
                        min_value=1,
                        max_value=file_count,
                        value=100,
                        key="n_slices_input",
                    )

                if st.button("Load Series"):
                    # Snapshot the clicked values. The read and its progress live
                    # on a worker; only the finished volume is applied to state
                    # by the main script (see visualization.actions).
                    from visualization.actions import series_file_list

                    enqueue_series(
                        session_token(),
                        series_file_list(selected_series, n_slices, data_path),
                        selected_series,
                    )

    return volume, projection_geometry


def _ensure_geometry(projection_geometry):
    """Return the active geometry, restoring the default on a fresh start.

    Always show a geometry: both tabs (projection count, 3D overlay) need one.
    An explicit load or edit already wrote session state, so this only fills
    the gap where nothing was ever selected.

    Args:
        projection_geometry: Currently active geometry, or None.

    Returns:
        The active or default geometry.
    """
    if projection_geometry is not None:
        return projection_geometry

    projection_geometry = default_geometry()
    st.session_state["projection_geometry"] = projection_geometry
    st.session_state["geometry_loaded_original"] = projection_geometry
    st.session_state["geometry_is_default"] = True
    return projection_geometry


def startup_job_name() -> str:
    """Return this session's startup job name.

    The registry is process-global, so a single fixed name would make every
    session after the first observe the previous session's finished job and
    skip loading entirely. Each session therefore gets its own job, which is
    also what it needs: the resulting volume lives in that session's state.
    """
    token = st.session_state.get("startup_job_token")
    if token is None:
        token = uuid.uuid4().hex
        st.session_state["startup_job_token"] = token
    return f"startup-{token}"


def create_demo_volume_job():
    """Return a callable that builds the demo phantom.

    Kept free of Streamlit calls so it can run in a worker thread: the caller
    stores the returned ``Volume`` in session state from the main script.
    """
    from visualization.phantom import create_demo_volume

    def build():
        return create_demo_volume()

    return build


def restore_last_session() -> None:
    """Re-seed session state from the persisted last-session record.

    A browser reload starts a new Streamlit session and wipes session_state:
    the volume, geometry and demo state are gone even though the caches
    survived. The empty state's "Restore last session" button calls this: a
    DICOM record restores the volume from the in-memory cache (a reload keeps
    the server process, so this is a cache hit), a demo record rebuilds the
    coherent demo trio (its ideal forward projection is disk-cached).
    """
    record = load_last_session()
    if record is None:
        return
    kind, files = record
    if kind == KIND_DEMO:
        load_demo_volume()
        return

    with st.spinner("Restoring last volume..."):
        volume = load_volume_cached([str(f) for f in files])

    st.session_state["volume"] = volume
    st.session_state["series"] = _series_stub(
        "Restored series", "Restored", volume.n_slices
    )
    st.session_state["loaded_files"] = files
    st.session_state.pop("demo_mode", None)
    # New volume: drop cached slice indices so clamp_slice_state re-centers.
    for k in ("axial_slice", "coronal_slice", "sagittal_slice"):
        st.session_state.pop(k, None)
    st.toast(f"Restored last volume ({len(files)} slices)!")


def should_startup_load() -> bool:
    """Whether the app loads data automatically on start.

    Always ``False``: startup shows the empty state and the user picks image
    data or the demo phantom. Kept as a function so the policy lives in one
    place and has a test.
    """
    return False


def load_demo_volume(phantom: str = "shepp-logan"):
    """Load the selected demo phantom with its coherent dummy measurement.

    The demo is a self-contained trio (T-93): the phantom volume, a dummy
    CBCT geometry that sees it, and a synthetic measured sinogram. The
    Shepp-Logan head gets the light scatter (T-11-06) + Poisson noise; the
    geometry-check phantoms (Kugelwald, single voxel — T-11-13) get pure
    line integrals, so their measured-vs-simulated comparison is exact.
    Seeding them together makes the Sinogram Inspection comparison live
    immediately, without real scanner data. The ideal forward projection is
    disk-cached per phantom, so this costs ~3.5 s after the first
    generation (~13-23 s fresh for the head).
    """
    from visualization.phantom import (
        DEMO_PHANTOM_LABELS,
        DEMO_SCATTER_SIGMA_MM,
        DEMO_SPR,
        create_dummy_measured_sinogram,
    )

    dummy = create_dummy_measured_sinogram(
        phantom=phantom, spr=DEMO_SPR, scatter_sigma_mm=DEMO_SCATTER_SIGMA_MM
    )
    st.session_state["volume"] = dummy.volume
    st.session_state["demo_mode"] = True
    st.session_state["series"] = _series_stub(
        f"Demo Phantom ({DEMO_PHANTOM_LABELS[phantom].split(' (')[0]})",
        "Demo",
        dummy.volume.n_slices,
    )
    st.session_state["projection_geometry"] = dummy.geometry
    st.session_state["geometry_is_default"] = False
    st.session_state["geometry_loaded_original"] = dummy.geometry
    st.session_state["sinogram"] = dummy.sinogram
    # The dummy is the full detector and every projection of its geometry,
    # so "all" makes the simulated side reproduce it exactly: one click on
    # "Run Forward Projection" yields matching shapes and a live comparison.
    st.session_state["sample_proj_mode"] = "all"
    st.session_state["sample_row_mode"] = "all"
    st.session_state["sample_col_mode"] = "all"
    # New geometry: drop cached widget values so the geometry form prefills
    # the dummy values instead of stale ones.
    clear_geometry_edit_state()
    st.toast("Loaded demo phantom with dummy measurement!")
    save_last_demo()
    return dummy.volume
