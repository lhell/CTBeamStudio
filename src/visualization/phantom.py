"""Shepp-Logan phantom generators for testing.

The 2D phantom is the classic ellipse-based Shepp-Logan slice. The 3D phantom
is built from true ellipsoids (not by stacking the 2D slice), so coronal and
sagittal reconstructions show a realistic head profile.

The module also synthesizes a dummy *measured* sinogram for the 3D phantom:
forward projection + scatter + Poisson noise (see
create_dummy_measured_sinogram).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Optional

import numpy as np

from backend.volume import Volume

if TYPE_CHECKING:
    # Annotations only (strings via ``from __future__ import annotations``);
    # importing these at runtime would pull pydicom into every phantom use.
    from backend.geometry import ProjectionGeometry
    from backend.loaders.sinogram import SinogramData

# 1 phantom unit = 100 mm. This maps the classical Shepp-Logan parameter
# table onto a realistically sized head (~138 x 184 x 180 mm).
PHANTOM_UNIT_MM = 100.0

AIR_HU = -1000

# 3D Shepp-Logan ellipsoids: (x0, y0, z0, a, b, c, theta_deg, hu)
# Geometry follows Kak & Slaney, re-oriented onto the patient frame so the
# first (anterior, source angle 0 deg) projection shows the classic upright
# phantom: the classic in-plane horizontal axis runs along y (patient
# left-right) and the classic vertical axis along z, while x (anterior-
# posterior) is the through-plane axis. a is the semi-axis along y, b along
# z, c along x. The classical densities are replaced by absolute Hounsfield
# units. Components are painted outside-in, so inner structures overwrite
# outer ones.
ELLIPSOIDS_3D = (
    (0.0, 0.0, 0.0, 0.69, 0.92, 0.90, 0.0, 1000),  # skull
    (0.0, 0.0, -0.0184, 0.6624, 0.874, 0.88, 0.0, 40),  # brain
    (0.0, 0.22, 0.0, 0.11, 0.31, 0.22, -18.0, 30),  # white matter (left, +y)
    (0.0, -0.22, 0.0, 0.16, 0.41, 0.21, 18.0, 30),  # white matter (right, -y)
    (-0.15, 0.0, 0.35, 0.21, 0.25, 0.35, 0.0, 25),  # large superior structure
    (0.25, 0.0, 0.1, 0.046, 0.046, 0.046, 0.0, 10),  # ventricle (z = +0.1)
    (0.25, 0.0, -0.1, 0.046, 0.046, 0.046, 0.0, 10),  # ventricle (z = -0.1)
    (0.0, -0.08, -0.605, 0.046, 0.023, 0.05, 0.0, 60),  # small lesion
    (0.0, 0.0, -0.606, 0.023, 0.011, 0.05, 0.0, 60),  # small lesion
    (0.0, 0.06, -0.605, 0.023, 0.046, 0.05, 0.0, 60),  # small lesion
)


def create_shepp_logan_phantom(size: int = 256) -> np.ndarray:
    """
    Create a Shepp-Logan head phantom.

    The 2D result is the classic Kak & Slaney slice: the column axis is the
    classic horizontal (patient left-right in the 3D phantom,
    :func:`create_shepp_logan_3d`) and the row axis the classic vertical.

    Parameters
    ----------
    size : int
        Size of the phantom (size x size)

    Returns
    -------
    np.ndarray
        2D phantom array with values 0-1
    """
    # Create coordinate grid
    x = np.linspace(-1, 1, size)
    y = np.linspace(-1, 1, size)
    X, Y = np.meshgrid(x, y)

    # Initialize phantom
    phantom = np.zeros((size, size))

    # Shepp-Logan parameters: (x_center, y_center, a, b, theta, intensity)
    # a, b are semi-axes, theta is rotation angle in radians
    ellipses = [
        (0, 0, 0.69, 0.92, 0, 1.0),  # Outer ellipse (skull)
        (0, 0, 0.6624, 0.874, 0, 0.8),  # Inner ellipse
        (-0.22, 0, 0.31, 0.11, 0, -0.2),  # Left ellipse
        (0.22, 0, 0.41, 0.16, 0, -0.2),  # Right ellipse
        (0, 0.35, 0.21, 0.05, 0, 0.3),  # Top ellipse
        (0, -0.1, 0.046, 0.046, 0, 0.3),  # Center ellipse
        (0, -0.1, 0.046, 0.046, np.pi / 2, 0.3),  # Center ellipse rotated
        (-0.08, -0.605, 0.046, 0.023, 0, 0.3),  # Bottom left small
        (0.06, -0.605, 0.023, 0.046, 0, 0.3),  # Bottom right small
        (0, -0.605, 0.023, 0.031, 0, -0.2),  # Bottom center small
    ]

    for xc, yc, a, b, theta, intensity in ellipses:
        # Rotate coordinates
        cos_theta = np.cos(theta)
        sin_theta = np.sin(theta)
        X_rot = (X - xc) * cos_theta + (Y - yc) * sin_theta
        Y_rot = -(X - xc) * sin_theta + (Y - yc) * cos_theta

        # Check if point is inside ellipse
        inside = (X_rot / a) ** 2 + (Y_rot / b) ** 2 <= 1
        phantom[inside] = intensity

    return phantom


def create_shepp_logan_3d(
    size: int = 256,
    num_slices: int = 64,
    spacing: tuple[float, float, float] = (3.0, 0.75, 0.75),
) -> np.ndarray:
    """
    Create a true 3D Shepp-Logan head phantom as ellipsoids.

    Unlike a stacked 2D phantom, the ellipsoids have a finite extent along the
    z-axis, so coronal and sagittal slices show a head profile.

    Parameters
    ----------
    size : int
        Number of rows/columns per slice (size x size)
    num_slices : int
        Number of slices along z
    spacing : tuple
        (z_spacing, row_spacing, col_spacing) in mm. The generated ellipsoids
        are scaled by these spacings so the anatomy keeps its physical
        proportions in every plane.

    Returns
    -------
    np.ndarray
        3D phantom array (num_slices, size, size) in Hounsfield units (int16)
    """
    if size <= 0 or num_slices <= 0:
        raise ValueError("size and num_slices must be positive")
    if len(spacing) != 3 or any(s <= 0 for s in spacing):
        raise ValueError("spacing must contain three positive values")

    phantom = np.full((num_slices, size, size), AIR_HU, dtype=np.int16)

    # Classic phantom plane: u runs along the rows (y, patient left-right)
    # and v along the slices (z, the classic phantom vertical). The
    # through-plane axis is the columns (x, anterior-posterior), so the
    # first (anterior, source angle 0 deg) projection sees the classic
    # upright phantom.
    in_plane = (np.arange(size) - (size - 1) / 2.0) / PHANTOM_UNIT_MM
    u = in_plane * spacing[1]
    v = (np.arange(num_slices) - (num_slices - 1) / 2.0) * spacing[0] / PHANTOM_UNIT_MM
    V, U = np.meshgrid(v, u, indexing="ij")  # shapes (slices, rows)

    # Pre-rotate each ellipsoid once in the classic (y, z) plane.
    ellipsoids = []
    for x0, y0, z0, a, b, c, theta_deg, hu in ELLIPSOIDS_3D:
        theta = np.deg2rad(theta_deg)
        cos_t = np.cos(theta)
        sin_t = np.sin(theta)
        u_rot = ((U - y0) * cos_t + (V - z0) * sin_t) / a
        v_rot = (-(U - y0) * sin_t + (V - z0) * cos_t) / b
        ellipsoids.append((u_rot**2 + v_rot**2, x0, c, hu))

    x_axis = in_plane * spacing[2]

    for col_index, x_val in enumerate(x_axis):
        plane = phantom[:, :, col_index]  # view (slices, rows) = (z, y)
        for radial_sq, x0, c, hu in ellipsoids:
            remaining = 1.0 - ((x_val - x0) / c) ** 2
            if remaining <= 0.0:
                continue
            plane[radial_sq <= remaining] = hu

    return phantom


def create_shepp_logan_hu(
    size: int = 256,
    num_slices: int = 64,
    spacing: tuple[float, float, float] = (3.0, 0.75, 0.75),
) -> Volume:
    """
    Create a 3D Shepp-Logan phantom scaled to Hounsfield Units.

    HU mapping (painted outside-in):
    - Background: -1000 HU (air)
    - Skull: +1000 HU
    - Brain tissue: 40 HU, white matter 30 HU, superior structure 25 HU
    - Ventricles: 10 HU (CSF-like)
    - Small lesions: 60 HU

    Parameters
    ----------
    size : int
        Number of rows/columns per slice (size x size)
    num_slices : int
        Number of slices along z
    spacing : tuple
        (z_spacing, row_spacing, col_spacing) in mm
        Default is anisotropic: (3.0, 0.75, 0.75), giving a 192 mm FOV that
        fits the ~180 mm tall phantom.

    Returns
    -------
    Volume
        Volume with HU values and spacing metadata
    """
    phantom = create_shepp_logan_3d(size, num_slices, spacing)

    # Center the volume on the rotation axis: the parallelproj cone circles
    # the world origin, so the first voxel sits at minus half the voxel-centre
    # extent per axis (DICOM order x, y, z). Without this the head parks in
    # the +x/+y/+z octant — outside the in-plane FOV and half outside the
    # cone in z.
    z_spacing, row_spacing, col_spacing = spacing
    origin = (
        -0.5 * (size - 1) * float(col_spacing),
        -0.5 * (size - 1) * float(row_spacing),
        -0.5 * (num_slices - 1) * float(z_spacing),
    )

    return Volume(
        array=phantom,
        spacing=spacing,
        origin=origin,
        meta={"unit": "HU", "phantom": "shepp-logan"},
    )


def create_demo_volume(
    size: int = 256,
    num_slices: int = 64,
    spacing: tuple[float, float, float] = (3.0, 0.75, 0.75),
) -> Volume:
    """
    Create a demo Volume for testing without real DICOM data.

    This is an alias for create_shepp_logan_hu().

    Parameters
    ----------
    size : int
        Number of rows/columns per slice (size x size)
    num_slices : int
        Number of slices along z
    spacing : tuple
        (z_spacing, row_spacing, col_spacing) in mm

    Returns
    -------
    Volume
        Volume with HU values and spacing metadata
    """
    return create_shepp_logan_hu(size, num_slices, spacing)


# ---------------------------------------------------------------------------
# Geometry-check phantoms: single voxel + "Kugelwald" sphere forest (T-11-13)
# ---------------------------------------------------------------------------

# 64^3 volumes, 1 mm spacing, centered on the rotation axis (origin chosen so
# the center voxel sits at the world origin — same convention the DICOM
# roundtrip in tests/unit/test_single_voxel_projection.py verifies).
CHECK_SIZE = 64
CHECK_ORIGIN = (-31.0, -32.0, -32.0)
CHECK_SPACING = (1.0, 1.0, 1.0)

# (radius_mm, angle_deg, z_mm) — 8 ring spheres + the center sphere. The
# ring angles carry a +12 deg global rotation (verified numerically) so that
# no two spheres share a line of sight in any of the 8 demo views (min
# projected separation 11 px), while all 3D distances to the center stay
# unique (min gap 1.4 mm) — every sphere is identifiable by its distance.
KUGELWALD_SPHERES_MM = (
    (10.0, 34.5, -8.0),
    (12.0, 79.5, 8.0),
    (16.0, 124.5, -8.0),
    (18.0, 169.5, 8.0),
    (22.0, 214.5, -8.0),
    (24.0, 259.5, 8.0),
    (26.0, 304.5, -8.0),
    (28.0, 349.5, 8.0),
    (0.0, 0.0, 0.0),
)
KUGELWALD_SPHERE_HU = 1000.0
KUGELWALD_RADIUS_VOX = 1.5
SINGLE_VOXEL_HU = 500.0


def _check_volume(array: np.ndarray, phantom: str) -> Volume:
    return Volume(
        array=array,
        spacing=CHECK_SPACING,
        origin=CHECK_ORIGIN,
        meta={"unit": "HU", "phantom": phantom},
    )


def create_single_voxel_hu() -> Volume:
    """64^3 HU volume with exactly one dense voxel at the world origin.

    The sharpest geometry probe: its projection must land on the detector
    center at every gantry angle. The voxel sits at loaded index (32, 32, 31)
    — the position the DICOM roundtrip in
    ``tests/unit/test_single_voxel_projection.py`` verifies.
    """
    hu = np.full((CHECK_SIZE,) * 3, -1000.0, dtype=np.int16)
    hu[CHECK_SIZE // 2, CHECK_SIZE // 2, CHECK_SIZE // 2 - 1] = np.int16(
        SINGLE_VOXEL_HU
    )
    return _check_volume(hu, "single-voxel")


def create_kugelwald_hu() -> Volume:
    """ "Kugelwald" sphere forest: 9 spheres, unique distance to the center.

    One sphere on the rotation axis and 8 on a ring (radii 10..28 mm, z
    alternating +/-8 mm); see ``KUGELWALD_SPHERES_MM`` for the layout and its
    separation guarantees.
    """
    hu = np.full((CHECK_SIZE,) * 3, -1000.0, dtype=np.int16)
    zz, yy, xx = np.mgrid[0:CHECK_SIZE, 0:CHECK_SIZE, 0:CHECK_SIZE]
    for radius, a_deg, z_mm in KUGELWALD_SPHERES_MM:
        a = np.deg2rad(a_deg)
        wx, wy = radius * np.cos(a), radius * np.sin(a)
        cz = int(round(z_mm - CHECK_ORIGIN[2]))
        cy = int(round(wy - CHECK_ORIGIN[1]))
        cx = int(round(wx - CHECK_ORIGIN[0]))
        mask = (zz - cz) ** 2 + (yy - cy) ** 2 + (xx - cx) ** 2 <= (
            KUGELWALD_RADIUS_VOX**2
        )
        hu[mask] = np.int16(KUGELWALD_SPHERE_HU)
    return _check_volume(hu, "kugelwald")


# Demo phantom registry (T-11-13): the choice behind the demo phantom
# selectbox. Geometry-check phantoms ("kugelwald", "single-voxel") get a
# clean measured sinogram (pure line integrals — no scatter, no noise) so
# the measured-vs-simulated comparison is exact by construction.
DEMO_PHANTOM_LABELS = {
    "shepp-logan": "Shepp-Logan head (standard demo)",
    "kugelwald": "Kugelwald spheres (geometry check)",
    "single-voxel": "Single voxel (geometry check)",
}
GEOMETRY_CHECK_PHANTOMS = ("kugelwald", "single-voxel")
# Per-phantom cache files for the ideal forward projection.
DEMO_FP_CACHE = {
    "shepp-logan": Path("data/cache/dummy_fp_standard.npz"),
    "kugelwald": Path("data/cache/dummy_fp_kugelwald.npz"),
    "single-voxel": Path("data/cache/dummy_fp_single_voxel.npz"),
}


# ---------------------------------------------------------------------------
# Dummy measured sinogram: Shepp-Logan forward projection + scatter + noise
# ---------------------------------------------------------------------------

# Disk cache for the ideal (scatter/noise-free) forward projection of the
# standard dummy phantom. The forward projection is the only expensive step
# (~10 s on CPU for the standard-size head), so it is stored in the
# gitignored data/ directory and reused; scatter and noise are applied live,
# so changing spr/i0/seed never triggers a re-projection. Bump
# DUMMY_CACHE_VERSION when the projection path itself changes (v2: the
# phantom is now centered on the rotation axis).
DUMMY_FP_CACHE = Path("data/cache/dummy_fp_standard.npz")
DUMMY_CACHE_VERSION = 3

# Demo scatter realism (T-11-06): light scatter — visible contrast loss
# without the 25 mm halo that read as a geometric misalignment against the
# simulated side. Shared by both demo entry points (load_demo_volume and
# enqueue_dummy_measurement) so they cannot drift apart again.
DEMO_SPR = 0.05
DEMO_SCATTER_SIGMA_MM = 10.0


@dataclass(frozen=True)
class DummyMeasurement:
    """Coherent dummy demo trio: phantom volume, matching geometry, and a
    synthetic 'measured' sinogram, plus the generation parameters.

    Attributes:
        volume: The projected phantom (HU).
        geometry: The geometry the sinogram was projected with.
        sinogram: The simulated measurement as ``SinogramData`` (canonical
            (proj, row, col), format "synthetic", in memory — no file).
        params: Generation parameters (energy_kev, spr, scatter_sigma_mm,
            i0, seed, fp_from_cache).
    """

    volume: Volume
    geometry: ProjectionGeometry
    sinogram: SinogramData
    params: dict


def create_dummy_geometry(phantom: str = "shepp-logan") -> ProjectionGeometry:
    """Dummy CBCT geometry sized to the selected demo phantom.

    Shepp-Logan head: the default 64-row detector covers only ~32 mm of z at
    the isocenter (64 rows x 1 mm x SID/SDD), which would crop the ~180 mm
    tall head to a slab — this geometry uses 192 rows x 2 mm (collimation
    384 mm at the detector), covering 192 mm of z at the isocenter, while the
    512 columns x 1 mm cover the 192 mm wide FOV in-plane.

    Geometry-check phantoms (Kugelwald / single voxel, 64^3 mm volumes): the
    default detector (512 x 64 x 1 mm) with **8 projections per rotation**
    (45 deg steps) — the same 8 views the geometry tests pin, so the demo's
    measured sinogram and a full-geometry forward projection reproduce each
    other exactly.

    Parameters
    ----------
    phantom : str
        One of ``DEMO_PHANTOM_LABELS``.

    Returns
    -------
    ProjectionGeometry
        Circular scan (pitch 0) sized to the phantom.
    """
    from backend.geometry import ProjectionGeometry

    if phantom == "shepp-logan":
        return ProjectionGeometry(
            sdd=1000.0,
            sid=500.0,
            n_det_cols=512,
            n_det_rows=192,
            det_col_spacing_mm=1.0,
            det_row_spacing_mm=2.0,
            projections_per_rotation=60,
            source="dummy (Shepp-Logan head)",
        )
    if phantom in GEOMETRY_CHECK_PHANTOMS:
        return ProjectionGeometry(
            projections_per_rotation=8,
            source=f"dummy ({phantom})",
        )
    raise ValueError(
        f"unknown phantom {phantom!r}; expected one of {sorted(DEMO_PHANTOM_LABELS)}"
    )


def _fp_fingerprint(
    geometry: ProjectionGeometry, energy_kev: float, phantom: str = "shepp-logan"
) -> str:
    """Stable hash over everything that changes the ideal projection."""
    payload = {
        "version": DUMMY_CACHE_VERSION,
        "phantom": phantom,
        "energy_kev": float(energy_kev),
        "geometry": asdict(geometry),
    }
    blob = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def _load_cached_fp(
    cache_path: Path, fingerprint: Optional[str]
) -> Optional[np.ndarray]:
    """Return the cached ideal projection, or None on any mismatch."""
    if fingerprint is None or not cache_path.exists():
        return None
    try:
        with np.load(cache_path, allow_pickle=False) as npz:
            if str(npz["fingerprint"]) != fingerprint:
                return None
            return np.asarray(npz["projections"], dtype=np.float32)
    except (OSError, ValueError, KeyError):
        return None


def _save_cached_fp(
    cache_path: Path, projections: np.ndarray, fingerprint: str
) -> None:
    """Write the ideal projection to the cache (best effort)."""
    try:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            cache_path, projections=projections, fingerprint=fingerprint
        )
    except OSError:
        pass  # a read-only data directory must not fail the generation


def create_dummy_measured_sinogram(
    geometry: Optional[ProjectionGeometry] = None,
    *,
    volume: Optional[Volume] = None,
    phantom: str = "shepp-logan",
    energy_kev: float = 70.0,
    spr: float = 0.3,
    scatter_sigma_mm: float = 25.0,
    i0: float = 1e5,
    seed: Optional[int] = 42,
    use_cuda: bool = True,
    use_cache: bool = True,
    cache_path: Optional[Path] = None,
) -> DummyMeasurement:
    """
    Synthesize a dummy 'measured' sinogram for the selected demo phantom.

    The measurement is simulated in three steps:

    1. Forward projection of the phantom at ``energy_kev`` -> ideal line
       integrals. This is the only expensive step, so it is cached on disk
       under ``data/cache/`` per phantom and reused while phantom, geometry
       and energy are unchanged. Only the standard phantoms (``volume=None``)
       are cached; a custom ``volume`` always re-projects.
    2. Scatter: a Gaussian-blurred copy of the primary transmittance, added
       in the intensity domain with scatter-to-primary ratio ``spr``. The
       blur width ``scatter_sigma_mm`` is given at the detector and converted
       per axis, so the blur is isotropic in mm despite anisotropic detector
       spacing. Scatter adds counts, so the measured line integral is LOWER
       than the ideal one (the contrast-loss/cupping direction).
    3. Quantum noise: Poisson-distributed counts with ``i0`` incident photons
       per ray. Rays that would see fewer than one photon floor at one count
       (photon starvation).

    Geometry-check phantoms (``kugelwald``, ``single-voxel``) skip steps 2
    and 3 entirely: their measured sinogram is the pure, noise-free line
    integral, so the measured-vs-simulated comparison is exact by
    construction (on the same device path: CPU vs CUDA float ordering may
    differ at ~1e-6, which is physically meaningless). Their
    ``spr``/``scatter_sigma_mm``/``i0`` arguments are ignored.

    Demo-grade physics: the scatter model is a qualitative Gaussian blur and
    the noise is pure Poisson — real flat panels add electronic noise, gain
    non-uniformity and lag, and real beams are polyenergetic with beam
    hardening. Demo agreement values are therefore NOT a quantitative
    validation of the projector; they validate the geometric pipeline.

    Parameters
    ----------
    geometry : ProjectionGeometry, optional
        None uses :func:`create_dummy_geometry` for the selected phantom.
    volume : Volume, optional
        Phantom to project; None uses the selected demo phantom's standard
        volume.
    phantom : str
        One of ``DEMO_PHANTOM_LABELS``; selects volume, geometry and the
        per-phantom disk cache.
    energy_kev : float
        Monoenergetic energy for the HU -> 1/mm conversion.
    spr : float
        Scatter-to-primary ratio (0 disables scatter). Ignored for the
        geometry-check phantoms (always clean).
    scatter_sigma_mm : float
        Scatter blur width in mm at the detector. Ignored for the
        geometry-check phantoms.
    i0 : float
        Incident photons per ray (dose; sets the noise level). Ignored for
        the geometry-check phantoms.
    seed : int, optional
        RNG seed for reproducibility; None gives fresh noise per call.
    use_cuda : bool
        Whether the forward projection may use CUDA if available.
    use_cache : bool
        Whether the ideal projection may be read from / written to the disk
        cache.
    cache_path : Path, optional
        Cache file override (tests); None uses the per-phantom cache under
        ``data/cache/``.

    Returns
    -------
    DummyMeasurement
        The phantom volume, the geometry used, and the measured sinogram as
        ``SinogramData`` (canonical (proj, row, col), format "synthetic",
        in memory — no file behind it).
    """
    from scipy.ndimage import gaussian_filter

    from backend.attenuation import volume_for_projection
    from backend.forward_project import PARALLELPROJ_AVAILABLE, forward_project
    from backend.loaders.sinogram import CANONICAL, SelectionConfig, SinogramData

    if spr < 0:
        raise ValueError("spr must not be negative")
    if scatter_sigma_mm < 0:
        raise ValueError("scatter_sigma_mm must not be negative")
    if i0 <= 0:
        raise ValueError("i0 must be positive")
    if phantom not in DEMO_PHANTOM_LABELS:
        raise ValueError(
            f"unknown phantom {phantom!r}; expected one of "
            f"{sorted(DEMO_PHANTOM_LABELS)}"
        )
    # Geometry-check phantoms get a clean measured sinogram (pure line
    # integrals): no scatter, no noise — the comparison against a fresh
    # forward projection is then exact by construction.
    clean = phantom in GEOMETRY_CHECK_PHANTOMS

    if geometry is None:
        geometry = create_dummy_geometry(phantom)

    cache_file = cache_path if cache_path is not None else DEMO_FP_CACHE[phantom]
    cacheable = volume is None and use_cache
    if volume is None:
        if phantom == "shepp-logan":
            # Standard physical size: ~138 x 184 x 180 mm head in a 192 mm
            # FOV, centered on the rotation axis so the whole head is inside
            # the cone (create_shepp_logan_hu centers its origin since T-95).
            volume = create_shepp_logan_hu()
        elif phantom == "kugelwald":
            volume = create_kugelwald_hu()
        else:
            volume = create_single_voxel_hu()

    fingerprint = (
        _fp_fingerprint(geometry, energy_kev, phantom=phantom) if cacheable else None
    )
    ideal = _load_cached_fp(cache_file, fingerprint)
    fp_from_cache = ideal is not None
    if ideal is None:
        result = forward_project(
            volume_for_projection(volume, energy_kev),
            geometry,
            use_cuda=use_cuda,
        )
        ideal = np.asarray(result.projections, dtype=np.float32)
        if cacheable and PARALLELPROJ_AVAILABLE:
            _save_cached_fp(cache_file, ideal, fingerprint)

    if clean:
        measured = ideal
    else:
        # Primary transmittance with I0 = 1, then scatter + quantum noise.
        primary = np.exp(-ideal)
        if spr > 0.0 and scatter_sigma_mm > 0.0:
            sigma_px = (
                0.0,  # no blur along the projection axis: scatter is per-frame
                scatter_sigma_mm / float(geometry.det_row_spacing_mm),
                scatter_sigma_mm / float(geometry.det_col_spacing_mm),
            )
            scatter = spr * gaussian_filter(primary, sigma=sigma_px, mode="nearest")
        else:
            scatter = np.zeros_like(primary)

        lam = (primary + scatter).astype(np.float64) * float(i0)
        rng = np.random.default_rng(seed)
        counts = rng.poisson(lam)
        measured = (-np.log(np.maximum(counts, 1) / float(i0))).astype(np.float32)

    sinogram = SinogramData(
        data=measured,
        geometry=geometry,
        selection=SelectionConfig(),
        original_shape=tuple(measured.shape),
        source_axis_order=CANONICAL,
        path=None,
        format="synthetic",
    )
    params = {
        "phantom": phantom,
        "energy_kev": energy_kev,
        "spr": 0.0 if clean else spr,
        "scatter_sigma_mm": scatter_sigma_mm,
        "i0": None if clean else i0,
        "seed": None if clean else seed,
        "fp_from_cache": fp_from_cache,
    }
    return DummyMeasurement(
        volume=volume, geometry=geometry, sinogram=sinogram, params=params
    )


if __name__ == "__main__":
    import matplotlib.pyplot as plt

    # Create phantom
    phantom = create_shepp_logan_phantom(256)

    # Display
    plt.figure(figsize=(6, 6))
    plt.imshow(phantom, cmap="gray")
    plt.title("Shepp-Logan Phantom")
    plt.colorbar(label="Intensity")
    plt.axis("off")
    plt.savefig("shepp_logan_phantom.png", dpi=150, bbox_inches="tight")
    plt.show()

    print(f"Phantom shape: {phantom.shape}")
    print(f"Value range: [{phantom.min():.3f}, {phantom.max():.3f}]")

    # Also show HU version
    vol = create_demo_volume()
    print("\nDemo Volume:")
    print(f"  Shape: {vol.shape}")
    print(f"  Spacing: {vol.spacing}")
    print(f"  HU range: [{vol.array.min()}, {vol.array.max()}]")
