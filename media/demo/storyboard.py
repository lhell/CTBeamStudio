"""Storyboards for the demo screencast (driven by record_screen.py).

A storyboard is a function ``run(ctx)`` (registered in ``BOARDS``) that gets
a ``Session`` with the choreography primitives. Scene boundaries are marked
with ``ctx.mark("S<n>")`` — they land in the recording's meta.json with
capture-relative times and are what scenes.json pins its ``gif_t0/t1``
against.

Keep the tour tight: every second of wall time here is either footage or
trim work later. Long waits (phantom load, forward projection) are waited
out so the completion moments land on video, then cut in post via the
scene's ``trim`` ranges in scenes.json.
"""

from __future__ import annotations

import json
import time

# main area vs sidebar x positions for wheel scrolls (1440x810 viewport)
MAIN_X = 720
SIDEBAR_X = 160


def wait_app_ready(ctx, timeout: float = 90.0) -> None:
    """Fresh session: wait for the empty state's load button."""
    ctx.wait_text("Load Demo Phantom", timeout=timeout)
    ctx.wait_text_gone("Loading …", timeout=timeout)


def poke_rerun(ctx) -> None:
    """Force an app rerun by double-toggling the CUDA checkbox.

    Streamlit only applies queued results on a rerun, and the queue poller
    does not mount when a fast item finishes before the enqueue run ends
    (audit 2026-11-27 #7): the result then waits for the next widget event.
    The CUDA checkbox is the safest poke target on this machine — a
    CPU-only parallelproj build projects on the CPU regardless of its
    value (the caption under it says so), and the double toggle restores
    it.
    """
    ctx.click_checkbox("Use CUDA")
    ctx.sleep(0.6)
    ctx.click_checkbox("Use CUDA")


def wait_queued(
    ctx, text: str, timeout: float = 150.0, poke_every: float = 9.0
) -> None:
    """Wait for a queue-state text, forcing reruns while waiting.

    Waits on stable rendered state (queue rows), not toasts: a toast only
    lives ~4 s, while a row reflects the applied state on every rerun.
    """
    deadline = time.monotonic() + timeout
    next_poke = time.monotonic() + poke_every
    needle = json.dumps(text)
    while True:
        if bool(ctx.js(f"document.body.innerText.includes({needle})")):
            return
        if time.monotonic() > deadline:
            ctx.debug_dump(f"wait timeout: {text}")
            raise SystemExit(f"timeout waiting for {text!r}")
        if time.monotonic() >= next_poke:
            poke_rerun(ctx)
            next_poke = time.monotonic() + poke_every
            continue
        time.sleep(0.2)


def smoke(ctx) -> None:
    """~6 s sanity check: load, hover the demo button, no clicks."""
    wait_app_ready(ctx)
    ctx.mark("smoke ready")
    pos = ctx.locate("Load Demo Phantom")
    ctx.cursor(*pos)
    ctx.sleep(2.5)
    ctx.mark("smoke end")


def demo(ctx) -> None:
    """The full demo tour (scenes S1-S9, see docs/demo-recording.md)."""
    # -- S1: fresh app, load the demo phantom --------------------------------
    wait_app_ready(ctx)
    ctx.sleep(0.8)
    ctx.mark("S1 load demo phantom")
    ctx.click_el("Load Demo Phantom")
    ctx.wait_text("Loaded demo phantom", timeout=30)
    ctx.wait_text_gone("RUNNING", timeout=120)
    ctx.sleep(1.2)

    # -- S2: 2D slice scrub ----------------------------------------------------
    ctx.mark("S2 axial scrub")
    ctx.click_el("Slice Options")
    ctx.sleep(0.6)
    ctx.slider_keys("Axial Slice", "ArrowRight", steps=3, gap=1.1)
    ctx.sleep(0.4)
    ctx.click_el("Slice Options")

    # -- S3: 3D overlay toggle, full-width 3D ---------------------------------
    ctx.mark("S3 3D overlay toggle")
    ctx.click_el("3D Options")
    ctx.sleep(0.6)
    ctx.click_checkbox("Show projections")  # off: bare iso-surface
    ctx.sleep(1.6)
    ctx.click_checkbox("Show projections")  # on: geometry overlay returns
    ctx.sleep(1.4)
    ctx.click_el("3D Options")
    ctx.click_el("3D", exact=True)
    ctx.sleep(2.2)

    # -- S4: sinogram tab, level/window expander -------------------------------
    ctx.mark("S4 sinogram tab + level/window")
    ctx.click_el("Sinogram Inspection")
    ctx.sleep(2.0)
    ctx.click_el("Level / Window")
    ctx.sleep(0.8)
    ctx.slider_keys("Level", "ArrowRight", steps=3, gap=0.9)
    ctx.sleep(1.2)
    ctx.click_el("Level / Window")

    # -- S5: forward projection options ----------------------------------------
    ctx.mark("S5 sample options")
    ctx.click_el("Forward Projection")
    ctx.sleep(1.8)

    # -- S6: run forward projection, queue window, wait ------------------------
    ctx.mark("S6 run forward projection")
    ctx.click_el("Run Forward Projection")
    ctx.wait_text("Added to queue", timeout=15)
    ctx.sleep(0.8)
    ctx.wheel(SIDEBAR_X, 400, 600, steps=2)  # sidebar down to the queue window
    ctx.sleep(4.0)
    wait_queued(ctx, "60/60", timeout=300)  # finished row in the queue window
    ctx.wheel(SIDEBAR_X, 400, -700, steps=2)  # sidebar back up
    ctx.sleep(1.0)

    # -- S7: results -------------------------------------------------------------
    ctx.mark("S7 results")
    ctx.click_el("Sinogram Inspection")
    ctx.sleep(2.6)
    ctx.scroll_to_text("Metrics per slice")
    ctx.sleep(2.4)

    # -- S8: projection scrub + row sinogram -----------------------------------
    ctx.mark("S8 projection scrub")
    ctx.scroll_to_text("Projection index")
    ctx.sleep(0.5)
    ctx.slider_keys("Projection index", "ArrowRight", steps=3, gap=1.5)
    ctx.scroll_to_text("Row index")
    ctx.sleep(2.2)

    # -- S9: switch to the Kugelwald geometry check, fast run ------------------
    ctx.mark("S9 kugelwald geometry check")
    ctx.click_el("Measurements", exact=True)
    ctx.sleep(0.8)
    ctx.scroll_to_text("Demo phantom")
    ctx.sleep(0.6)
    ctx.select_option("Demo phantom", "Kugelwald spheres (geometry check)")
    ctx.sleep(1.5)
    ctx.click_el("Generate dummy measurement")
    # the tiny cached run can finish before the enqueue run's poller mounts,
    # so force the applying rerun (poke) and wait on the queue row, not the
    # toast
    ctx.click_el("Forward Projection")
    ctx.sleep(1.0)
    wait_queued(ctx, "Dummy measurement · done", timeout=120)
    ctx.sleep(1.2)
    ctx.click_el("Run Forward Projection")
    wait_queued(ctx, "8/8", timeout=120)
    ctx.sleep(0.8)
    ctx.click_el("Sinogram Inspection")
    ctx.sleep(3.0)


BOARDS = {
    "SMOKE": smoke,
    "DEMO": demo,
}
