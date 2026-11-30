"""Demo phantom choice (T-11-13): per-phantom geometry, cache and the clean
measured sinogram for the geometry-check phantoms."""

from pathlib import Path

import numpy as np
import pytest

from backend.attenuation import volume_for_projection
from backend.forward_project import forward_project
from visualization.phantom import (
    DEMO_FP_CACHE,
    DEMO_PHANTOM_LABELS,
    GEOMETRY_CHECK_PHANTOMS,
    create_dummy_geometry,
    create_dummy_measured_sinogram,
    create_kugelwald_hu,
)


def test_phantom_registry_covers_all_choices():
    """The selectbox choices and the per-phantom caches stay in sync."""
    assert (
        set(DEMO_PHANTOM_LABELS)
        == set(DEMO_FP_CACHE)
        == {
            "shepp-logan",
            "kugelwald",
            "single-voxel",
        }
    )
    assert set(GEOMETRY_CHECK_PHANTOMS) == {"kugelwald", "single-voxel"}


def test_geometry_check_phantoms_use_eight_view_geometries():
    """The small check phantoms project 8 views per rotation (45 deg steps),
    so the demo's measured sinogram and a full-geometry FP match exactly."""
    for phantom in GEOMETRY_CHECK_PHANTOMS:
        geom = create_dummy_geometry(phantom)
        assert geom.projections_per_rotation == 8
        assert geom.pitch == 0.0


def test_geometry_check_phantom_measured_is_clean_line_integral(tmp_path):
    """For the geometry-check phantoms the measured sinogram must be the
    pure, noise-free line integral: bit-identical to a fresh forward
    projection of the same volume and geometry."""
    for phantom in GEOMETRY_CHECK_PHANTOMS:
        dummy = create_dummy_measured_sinogram(
            phantom=phantom, cache_path=tmp_path / f"{phantom}.npz"
        )
        assert dummy.params["spr"] == 0.0
        assert dummy.params["i0"] is None

        res = forward_project(
            volume_for_projection(dummy.volume, 70.0),
            dummy.geometry,
            use_cuda=False,
        )
        assert np.array_equal(dummy.sinogram.data, res.projections), phantom


def test_per_phantom_cache_roundtrip(tmp_path):
    """Each phantom caches its ideal projection under its own file; the
    second call reuses it (fp_from_cache) with identical data."""
    first = create_dummy_measured_sinogram(
        phantom="kugelwald", cache_path=tmp_path / "k.npz"
    )
    assert first.params["fp_from_cache"] is False
    assert (tmp_path / "k.npz").exists()

    second = create_dummy_measured_sinogram(
        phantom="kugelwald", cache_path=tmp_path / "k.npz"
    )
    assert second.params["fp_from_cache"] is True
    assert np.array_equal(first.sinogram.data, second.sinogram.data)

    # The Shepp-Logan cache file name is unchanged (existing cache stays
    # valid apart from the fingerprint version bump).
    assert DEMO_FP_CACHE["shepp-logan"] == Path("data/cache/dummy_fp_standard.npz")


def test_unknown_phantom_rejected():
    with pytest.raises(ValueError, match="unknown phantom"):
        create_dummy_measured_sinogram(phantom="nope")
    with pytest.raises(ValueError, match="unknown phantom"):
        create_dummy_geometry("nope")


def test_scatter_and_noise_path_actually_fires(tmp_path):
    """The Shepp-Logan demo's measured sinogram goes through Gaussian-blur
    scatter + Poisson noise — assert that path actually fires with the right
    signature, so it cannot silently break into a clean (== FP) sinogram.

    Uses the small Kugelwald volume as the projected object (fast) with the
    Shepp-Logan phantom mode: the clean bypass keys off the phantom, so the
    scatter/noise stage still runs."""
    vol = create_kugelwald_hu()
    geom = create_dummy_geometry("kugelwald")
    dummy = create_dummy_measured_sinogram(
        volume=vol,
        geometry=geom,
        phantom="shepp-logan",
        spr=0.3,
        cache_path=tmp_path / "scatter.npz",
    )
    fp = forward_project(
        volume_for_projection(vol, 70.0), geom, use_cuda=False
    ).projections
    measured = dummy.sinogram.data
    assert measured.shape == fp.shape
    assert not np.array_equal(measured, fp), "scatter/noise stage did not fire"
    diff = measured - fp
    # Scatter adds intensity -> the measured line integral is LOWER than the
    # ideal one (the contrast-loss direction), systematically.
    assert float(diff.mean()) < 0, f"scatter signature missing: mean {diff.mean():.4f}"
    # Quantum noise: the residual fluctuates (Poisson, i0 = 1e5 -> ~0.003+).
    assert float(diff.std()) > 0.001, f"noise signature missing: std {diff.std():.5f}"
