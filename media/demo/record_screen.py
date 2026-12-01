"""Record a Streamlit screencast over CDP for the demo GIF and video.

Durable replacement for the throwaway PowerShell CDP recorders referenced by
docs/superpowers/plans/2026-11-17-demo-gif-generation.md (they lived in
%TEMP% and were lost between sessions). Everything a recording needs now
lives in this file plus storyboard.py next to it; the how-to is
docs/demo-recording.md.

Pipeline position::

    record_screen.py record   ->  work/rec-<ts>/frames + list.txt (+ marks)
    record_screen.py encode   ->  ctbeam_demo.gif (in this directory)
    record_voice.py + build_video.py  ->  the narrated MP4

Usage (inside the ctbeamstudio env, app running on localhost:8501):

    python media/demo/record_screen.py record                 # demo storyboard
    python media/demo/record_screen.py record --storyboard smoke
    python media/demo/record_screen.py encode --frames media/demo/work/rec-<ts> --out media/demo/ctbeam_demo.gif

How it works: the recorder drives a headless Edge via the DevTools protocol.
One websocket carries the choreography (main thread), a second one feeds the
frame poller (background thread), so screenshots interleave with the actions
instead of pausing them. Frames are JPEG-captured at the viewport size
(1440x810, the same as the 2026-11-17 recording), deduplicated by hash and
written with their capture times to an ffconcat list. ``encode`` turns that
into the GIF with the quality ladder's preferred settings.

Scene boundaries: the storyboard calls ``ctx.mark("S3")`` as scenes start;
the marks land in meta.json with capture-relative times, which is what
scenes.json's ``gif_t0/t1`` are pinned against (spot-check on a contact
sheet, but the marks are the ground truth).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import importlib
import json
import re
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"

# Viewport of the recording. 1440x810 is the 16:9 size the 2026-11-17 GIF
# used; `encode` downscales to 1280x720, so text stays crisp.
VIEW_W, VIEW_H = 1440, 810

EDGE_PATHS = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)

# GIF quality ladder (from the 2026-11-17 plan). First entry wins if the
# size fits; later entries trade fps/colors/width for bytes. Never go below
# the last row.
GIF_LADDER = (
    {"fps": 7, "width": 1280, "colors": 256, "dither": "sierra2_4a"},
    {"fps": 7, "width": 1280, "colors": 192, "dither": "sierra2_4a"},
    {"fps": 6, "width": 1280, "colors": 192, "dither": "bayer:bayer_scale=5"},
    {"fps": 6, "width": 960, "colors": 192, "dither": "sierra2_4a"},
)
GIF_BUDGET_MB = 32


# --------------------------------------------------------------------- cdp


class Cdp:
    """One DevTools websocket session to a page target."""

    def __init__(self, ws_url: str):
        import websocket

        self._ws = websocket.create_connection(
            ws_url, timeout=30, suppress_origin=True, max_size=None
        )
        self._id = 0

    def call(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        msg = {"id": self._id, "method": method, "params": params or {}}
        self._ws.send(json.dumps(msg))
        while True:
            reply = json.loads(self._ws.recv())
            if reply.get("id") == self._id:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']}")
                return reply.get("result", {})

    def close(self) -> None:
        try:
            self._ws.close()
        except Exception:
            pass


def _http_json(url: str, timeout: float = 5.0) -> object:
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


class Browser:
    """A headless Edge instance with a CDP endpoint, owned by this run."""

    def __init__(self, port: int, edge_path: str | None = None):
        self.port = port
        self.proc: subprocess.Popen | None = None
        self.ws_url: str | None = None
        path = edge_path or next((p for p in EDGE_PATHS if Path(p).exists()), None)
        if not path:
            raise SystemExit("msedge.exe not found; pass --edge-path")
        self.path = path

    def start(self, url: str, profile: Path) -> None:
        profile = Path(profile).resolve()  # Chromium needs an absolute path
        profile.mkdir(parents=True, exist_ok=True)
        args = [
            self.path,
            "--headless=new",
            f"--remote-debugging-port={self.port}",
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-extensions",
            "--disable-background-networking",
            "--no-proxy-server",
            "--lang=en-US",
            "--disable-features=Translate,TranslateUI",
            "--hide-scrollbars",
            f"--window-size={VIEW_W},{VIEW_H}",
            url,
        ]
        self.proc = subprocess.Popen(
            args,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                _http_json(f"http://127.0.0.1:{self.port}/json/version", timeout=2)
                break
            except Exception:
                time.sleep(0.3)
        else:
            raise SystemExit(f"Edge CDP endpoint did not come up on :{self.port}")
        self.ws_url = self._page_ws(url)

    def _page_ws(self, url: str) -> str:
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                targets = _http_json(f"http://127.0.0.1:{self.port}/json", timeout=2)
            except Exception:
                targets = []
            pages = [
                t
                for t in targets
                if t.get("type") == "page"
                and not t.get("url", "").startswith(("devtools://", "edge://"))
            ]
            # prefer a tab that already sits on the app URL (Edge opens it
            # from the command line), else the first plain page tab
            pages.sort(key=lambda t: not t.get("url", "").startswith(url))
            if pages:
                return pages[0]["webSocketDebuggerUrl"]
            time.sleep(0.3)
        raise SystemExit("no page target found in the recording browser")

    def stop(self) -> None:
        if self.proc is None:
            return
        subprocess.run(
            ["taskkill", "/PID", str(self.proc.pid), "/T", "/F"],
            capture_output=True,
            check=False,
        )
        self.proc = None


# ---------------------------------------------------------------- recorder


class FrameRecorder(threading.Thread):
    """Poll Page.captureScreenshot on its own CDP session and save frames.

    Identical consecutive frames are collapsed (the previous frame's
    duration grows), so a static UI does not explode the frame list. Times
    are capture-relative seconds; `list.txt` is ffconcat for the GIF encode.
    """

    def __init__(self, cdp: Cdp, out_dir: Path, min_gap: float = 0.15):
        super().__init__(daemon=True, name="frame-recorder")
        self.cdp = cdp
        self.out_dir = out_dir
        self.frames_dir = out_dir / "frames"
        self.min_gap = min_gap
        self.stop_evt = threading.Event()
        self.t0 = 0.0
        self.frames: list[tuple[float, Path]] = []
        self.error: BaseException | None = None

    def run(self) -> None:
        self.frames_dir.mkdir(parents=True, exist_ok=True)
        self.t0 = time.monotonic()
        last_hash = None
        try:
            while not self.stop_evt.is_set():
                started = time.monotonic()
                shot = self.cdp.call(
                    "Page.captureScreenshot",
                    {"format": "jpeg", "quality": 85},
                )
                raw = base64.b64decode(shot["data"])
                digest = hashlib.md5(raw).hexdigest()
                t = time.monotonic() - self.t0
                if digest != last_hash:
                    path = self.frames_dir / f"f{len(self.frames):05d}.jpg"
                    path.write_bytes(raw)
                    self.frames.append((t, path))
                    last_hash = digest
                # keep the poll cadence steady regardless of capture latency
                wait = self.min_gap - (time.monotonic() - started)
                if wait > 0:
                    time.sleep(wait)
        except BaseException as exc:  # noqa: BLE003 - surfaced to the main thread
            self.error = exc
        finally:
            self.t_end = time.monotonic() - self.t0

    def timeline(self) -> list[tuple[float, float, Path]]:
        """(start, duration, path) with duplicates collapsed."""
        out: list[tuple[float, float, Path]] = []
        total = (
            (time.monotonic() - self.t0)
            if self.is_alive()
            else getattr(self, "t_end", 0.0)
        )
        for i, (t, path) in enumerate(self.frames):
            t_next = (
                self.frames[i + 1][0]
                if i + 1 < len(self.frames)
                else max(t + 0.1, total)
            )
            out.append((t, max(0.02, t_next - t), path))
        return out

    def write_list(self) -> Path:
        """ffconcat list for ffmpeg; repeat the last file so its duration counts.

        Lives inside the frames dir with bare file names - the same layout
        build_video.py's ``--source <frames dir>`` expects.
        """
        entries = self.timeline()
        lines = ["ffconcat version 1.0"]
        for start, dur, path in entries:
            lines.append(f"file '{path.name}'")
            lines.append(f"duration {dur:.3f}")
        if entries:
            lines.append(f"file '{entries[-1][2].name}'")
        list_path = self.frames_dir / "list.txt"
        list_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return list_path


# ---------------------------------------------------------------- session


class Session:
    """Choreography primitives: find, click, wait, mark, cursor."""

    CURSOR_JS = """
    (() => {
      let cur = document.getElementById('demo-cursor');
      if (!cur) {
        cur = document.createElement('div');
        cur.id = 'demo-cursor';
        cur.style.cssText = [
          'position:fixed', 'left:0', 'top:0', 'width:20px', 'height:20px',
          'border-radius:50%', 'background:rgba(255,86,86,0.85)',
          'border:2px solid #fff', 'box-shadow:0 1px 6px rgba(0,0,0,0.55)',
          'z-index:2147483647', 'pointer-events:none',
          'transition:transform 0.28s ease-out', 'transform:translate(40px,40px)',
        ].join(';');
        document.body.appendChild(cur);
      }
      return true;
    })()
    """

    def __init__(self, cdp: Cdp, recorder: FrameRecorder):
        self.cdp = cdp
        self.rec = recorder
        self.marks: list[dict] = []

    STYLE_JS = """
    (() => {
      const style = document.createElement('style');
      style.textContent = [
        // hide Streamlit chrome that is not part of the app demo
        '#stDeployButton, [data-testid="stDeployButton"],',
        '[data-testid="stFooter"], footer { display: none !important; }',
      ].join('\\n');
      document.head.appendChild(style);
      return true;
    })()
    """

    # -- low level ------------------------------------------------------

    def js(self, expression: str, await_promise: bool = False):
        result = self.cdp.call(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": await_promise,
            },
        )
        value = result.get("result", {})
        if value.get("subtype") == "error" or result.get("exceptionDetails"):
            raise RuntimeError(f"js failed: {result.get('exceptionDetails') or value}")
        return value.get("value")

    def mouse(self, type_: str, x: float, y: float, **extra) -> None:
        self.cdp.call(
            "Input.dispatchMouseEvent",
            {"type": type_, "x": x, "y": y, "button": "left", "clickCount": 1, **extra},
        )

    def key(self, key: str, code: str, vk: int) -> None:
        for type_ in ("keyDown", "keyUp"):
            self.cdp.call(
                "Input.dispatchKeyEvent",
                {"type": type_, "key": key, "code": code, "windowsVirtualKeyCode": vk},
            )

    # -- cursor ----------------------------------------------------------

    def cursor(self, x: float, y: float) -> None:
        self.js(
            "document.getElementById('demo-cursor')"
            ".style.transform = `translate(${%f}px, ${%f}px)`;" % (x - 10, y - 10)
        )

    def click_at(self, x: float, y: float) -> None:
        """Trusted click at viewport coordinates (for SVG/canvas widgets)."""
        self.mouse("mousePressed", x, y)
        self.mouse("mouseReleased", x, y)

    # -- waits ------------------------------------------------------------

    def wait_text(self, substr: str, timeout: float = 30.0, poll: float = 0.15) -> None:
        expr = f"document.body.innerText.includes({json.dumps(substr)})"
        self._wait(expr, True, substr, timeout, poll)

    def wait_text_gone(
        self, substr: str, timeout: float = 60.0, poll: float = 0.15
    ) -> None:
        expr = f"document.body.innerText.includes({json.dumps(substr)})"
        self._wait(expr, False, substr, timeout, poll)

    def _wait(
        self, expr: str, want: bool, what: str, timeout: float, poll: float
    ) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if bool(self.js(expr)) == want:
                return
            time.sleep(poll)
        self.debug_dump(f"wait timeout: {what}")
        raise SystemExit(
            f"timeout waiting for {what!r} ({'present' if want else 'gone'})"
        )

    # -- marks ------------------------------------------------------------

    def mark(self, label: str) -> None:
        t = time.monotonic() - self.rec.t0 if self.rec.t0 else 0.0
        self.marks.append({"label": label, "t": round(t, 3)})
        print(f"  [{t:7.2f}s] {label}")

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    # -- element helpers ----------------------------------------------------

    # Streamlit widgets must be visible for a click to be shown on video, but
    # tabs keep inactive widgets in the DOM - hence the visibility filter.
    FIND_JS = """
    (() => {
      const want = %(want)s;
      const exact = %(exact)s;
      const sel = 'button, [role="tab"], [role="radio"], label, a, summary';
      const visible = el => el.offsetParent !== null && el.getClientRects().length;
      const text = el => (el.innerText || el.textContent || '').trim();
      const els = [...document.querySelectorAll(sel)]
        .filter(el => visible(el) && (exact ? text(el) === want : text(el).includes(want)));
      const el = els[%(idx)d];
      if (!el) return null;
      el.scrollIntoView({block: 'center'});
      const r = el.getBoundingClientRect();
      return [r.x + r.width / 2, r.y + r.height / 2];
    })()
    """

    def locate(
        self, text: str, exact: bool = True, idx: int = 0
    ) -> tuple[float, float]:
        """Center of a visible clickable element, scrolled into view."""
        js = self.FIND_JS % {
            "want": json.dumps(text),
            "exact": "true" if exact else "false",
            "idx": idx,
        }
        value = self.js(js)
        if value is None:
            self.debug_dump(f"locate failed: {text!r}")
            raise SystemExit(f"element not found: {text!r}")
        return value

    def click_el(self, text: str, exact: bool = False, idx: int = 0) -> None:
        """Cursor glides to the element, then it is clicked (re-found in the
        same JS call, so a rerun between locate and click cannot click a
        stale node)."""
        pos = self.locate(text, exact=exact, idx=idx)
        self.cursor(*pos)
        time.sleep(0.35)
        pos = self.locate(text, exact=exact, idx=idx)
        self.js(
            self.FIND_JS_CLICK
            % {
                "want": json.dumps(text),
                "exact": "true" if exact else "false",
                "idx": idx,
            }
        )

    FIND_JS_CLICK = """
    (() => {
      const want = %(want)s;
      const exact = %(exact)s;
      const sel = 'button, [role="tab"], [role="radio"], label, a, summary';
      const visible = el => el.offsetParent !== null && el.getClientRects().length;
      const text = el => (el.innerText || el.textContent || '').trim();
      const els = [...document.querySelectorAll(sel)]
        .filter(el => visible(el) && (exact ? text(el) === want : text(el).includes(want)));
      const el = els[%(idx)d];
      if (!el) return null;
      el.click();
      return true;
    })()
    """

    def click_checkbox(self, label: str) -> None:
        """Toggle the Streamlit checkbox whose text contains label."""
        js = """
        (() => {
          const want = %(want)s;
          const boxes = [...document.querySelectorAll('[data-testid="stCheckbox"]')]
            .filter(b => (b.textContent || '').includes(want) && b.offsetParent !== null);
          const box = boxes[0];
          if (!box) return null;
          const label = box.querySelector('label');
          label.scrollIntoView({block: 'center'});
          const r = label.getBoundingClientRect();
          label.click();
          return [r.x + r.width / 2, r.y + r.height / 2];
        })()
        """ % {"want": json.dumps(label)}
        value = self.js(js)
        if value is None:
            self.debug_dump(f"checkbox failed: {label!r}")
            raise SystemExit(f"checkbox not found: {label!r}")
        self.cursor(*value)

    KEYS = {
        "ArrowRight": ("ArrowRight", "ArrowRight", 39),
        "ArrowLeft": ("ArrowLeft", "ArrowLeft", 37),
        "ArrowUp": ("ArrowUp", "ArrowUp", 38),
        "ArrowDown": ("ArrowDown", "ArrowDown", 40),
    }

    def slider_thumb(self, label: str) -> tuple[float, float]:
        """Focus a slider thumb (matched on its label, hidden or visible)
        and return its center."""
        js = """
        (() => {
          const want = %(want)s;
          const blocks = [...document.querySelectorAll('[data-testid="stSlider"]')]
            .filter(b => (b.textContent || '').includes(want) && b.offsetParent !== null);
          const block = blocks[0];
          if (!block) return null;
          const thumb =
            block.querySelector('input[type="range"]') ||
            block.querySelector('[role="slider"]') ||
            block.querySelector('[tabindex]');
          if (!thumb) return null;
          thumb.scrollIntoView({block: 'center'});
          thumb.focus();
          const r = thumb.getBoundingClientRect();
          return [r.x + r.width / 2, r.y + r.height / 2];
        })()
        """ % {"want": json.dumps(label)}
        value = self.js(js)
        if value is None:
            self.debug_dump(f"slider failed: {label!r}")
            raise SystemExit(f"slider not found: {label!r}")
        self.cursor(*value)
        return value

    def slider_keys(
        self, label: str, key: str, steps: int = 1, gap: float = 1.1
    ) -> None:
        """Move a slider with trusted arrow keys (the proven way to drive
        Streamlit sliders from CDP; each step waits out one app rerun)."""
        self.slider_thumb(label)
        time.sleep(0.3)
        name, code, vk = self.KEYS[key]
        for _ in range(steps):
            self.key(name, code, vk)
            time.sleep(gap)

    def scroll_to_text(self, substr: str) -> None:
        """Smooth-scroll the first visible element containing substr into
        the middle of the viewport (main area and sidebar scroller alike).

        Matching uses textContent, not innerText: collapsed slider labels
        (label_visibility="collapsed") are hidden, so innerText drops them
        and the slider would never be found.
        """
        js = """
        (() => {
          const want = %(want)s;
          const walker = document.createTreeWalker(
            document.body, NodeFilter.SHOW_ELEMENT);
          const visible = el => el.offsetParent !== null && el.getClientRects().length;
          let best = null;
          while (walker.nextNode()) {
            const el = walker.currentNode;
            if ((el.textContent || '').includes(want) && visible(el)) {
              best = el;  // last (deepest) match wins
            }
          }
          if (!best) return null;
          best.scrollIntoView({behavior: 'smooth', block: 'center'});
          return true;
        })()
        """ % {"want": json.dumps(substr)}
        value = self.js(js)
        if value is None:
            self.debug_dump(f"scroll target failed: {substr!r}")
            raise SystemExit(f"scroll target not found: {substr!r}")

    def select_option(self, box_label: str, option: str) -> None:
        """Open a Streamlit selectbox (react-select) and pick one option.

        The control is an input[role="combobox"]; the dropdown opens on a
        real mousedown, so both the open and the pick use trusted mouse
        events at the element's coordinates.
        """
        js_open = """
        (() => {
          const want = %(want)s;
          const boxes = [...document.querySelectorAll('[data-testid="stSelectbox"]')]
            .filter(b => (b.textContent || '').includes(want) && b.offsetParent !== null);
          const box = boxes[0];
          if (!box) return null;
          const control = box.querySelector('input[role="combobox"], [role="combobox"]');
          if (!control) return null;
          control.scrollIntoView({block: 'center'});
          const r = control.getBoundingClientRect();
          return [r.x + r.width / 2, r.y + r.height / 2];
        })()
        """ % {"want": json.dumps(box_label)}
        value = self.js(js_open)
        if value is None:
            self.debug_dump(f"selectbox failed: {box_label!r}")
            raise SystemExit(f"selectbox not found: {box_label!r}")
        self.cursor(*value)
        time.sleep(0.4)
        self.click_at(*value)  # trusted mousedown opens the dropdown
        js_pick = """
        (() => {
          const want = %(want)s;
          const opts = [...document.querySelectorAll('[role="option"], li')]
            .filter(el => el.offsetParent !== null &&
              (el.textContent || '').trim() === want);
          const el = opts[opts.length - 1];
          if (!el) return null;
          const r = el.getBoundingClientRect();
          return [r.x + r.width / 2, r.y + r.height / 2];
        })()
        """ % {"want": json.dumps(option)}
        deadline = time.monotonic() + 6.0
        value = None
        while time.monotonic() < deadline:
            value = self.js(js_pick)
            if value is not None:
                break
            time.sleep(0.2)
        if value is None:
            self.debug_dump(f"option failed: {option!r}")
            raise SystemExit(f"option not found: {option!r}")
        self.cursor(*value)
        time.sleep(0.3)
        self.click_at(*value)  # trusted click selects the option

    def wheel(
        self, x: float, y: float, dy: float, steps: int = 3, gap: float = 0.35
    ) -> None:
        """Trusted wheel scroll at a point (main area or sidebar)."""
        for _ in range(steps):
            self.cdp.call(
                "Input.dispatchMouseEvent",
                {"type": "mouseWheel", "x": x, "y": y, "deltaX": 0, "deltaY": dy},
            )
            time.sleep(gap)

    # -- debugging ------------------------------------------------------

    def debug_dump(self, why: str) -> None:
        out = WORK / "debug"
        out.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%H%M%S")
        try:
            shot = self.cdp.call(
                "Page.captureScreenshot",
                {"format": "png", "captureBeyondViewport": False},
            )
            (out / f"fail_{stamp}.png").write_bytes(base64.b64decode(shot["data"]))
            (out / f"fail_{stamp}.txt").write_text(
                f"{why}\n\n{self.js('document.body.innerText.slice(0, 4000)')}",
                encoding="utf-8",
            )
        except Exception:
            pass


# ---------------------------------------------------------------- storyboards


def load_storyboard(name: str):
    """Resolve 'BOARD' in storyboard.py, or 'module:BOARD' for side boards
    (throwaway probe boards live in storyboard_probe.py, gitignored)."""
    sys.path.insert(0, str(ROOT))  # storyboard.py lives next to this script
    module_name, _, board_name = name.partition(":")
    if not board_name:
        module_name, board_name = "storyboard", module_name
    mod = importlib.import_module(module_name)
    board = getattr(mod, "BOARDS", {}).get(board_name.upper())
    if board is None:
        raise SystemExit(
            f"{module_name}.py has no storyboard {board_name.upper()!r}; "
            f"known: {sorted(getattr(mod, 'BOARDS', {}))}"
        )
    return board


def record(args: argparse.Namespace) -> Path:
    out_dir = (
        Path(args.out) if args.out else WORK / f"rec-{time.strftime('%Y%m%d-%H%M%S')}"
    )
    out_dir.mkdir(parents=True, exist_ok=True)
    profile = out_dir / "edge-profile"

    browser = Browser(args.port, args.edge_path)
    browser.start(args.url, profile)
    print(f"browser up on :{args.port}")

    cmd = Cdp(browser.ws_url)
    cap_cdp = Cdp(browser.ws_url)
    rec = FrameRecorder(cap_cdp, out_dir, min_gap=args.min_gap)
    ctx = Session(cmd, rec)

    cmd.call("Page.enable")
    cap_cdp.call("Page.enable")
    cmd.call("Runtime.enable")
    # pin the viewport: --window-size alone loses pixels to window chrome
    # (1440x810 came out as 1414x717)
    for session in (cmd, cap_cdp):
        session.call(
            "Emulation.setDeviceMetricsOverride",
            {
                "width": VIEW_W,
                "height": VIEW_H,
                "deviceScaleFactor": 1,
                "mobile": False,
            },
        )
        # the app has no theme config, so Streamlit follows the browser's
        # prefers-color-scheme - headless defaults to light, the demo is dark
        session.call(
            "Emulation.setEmulatedMedia",
            {"features": [{"name": "prefers-color-scheme", "value": "dark"}]},
        )
    # the reload-after-launch is deliberate: a page that was already loading
    # when we attached can hold a half-open Streamlit websocket (old pitfall)
    cmd.call("Page.navigate", {"url": args.url})
    # wait out the document before injecting anything into it
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if ctx.js("document.readyState") == "complete":
            break
        time.sleep(0.2)
    ctx.js(Session.CURSOR_JS)
    ctx.js(Session.STYLE_JS)

    rec.start()
    print(f"recording -> {out_dir}")
    status = 0
    try:
        board = load_storyboard(args.storyboard)
        board(ctx)
    except SystemExit as exc:
        print(f"ABORTED: {exc}", file=sys.stderr)
        status = 1
    except BaseException as exc:  # noqa: BLE003 - report and keep the frames
        print(f"ABORTED: {exc!r}", file=sys.stderr)
        status = 1
    finally:
        time.sleep(0.4)
        rec.stop_evt.set()
        rec.join(timeout=10)
        cap_cdp.close()

    list_path = rec.write_list()
    total = rec.timeline()[-1][0] + rec.timeline()[-1][1] if rec.frames else 0.0
    (out_dir / "meta.json").write_text(
        json.dumps(
            {
                "url": args.url,
                "storyboard": args.storyboard,
                "size": [VIEW_W, VIEW_H],
                "frames": len(rec.frames),
                "duration_s": round(total, 3),
                "started_utc": time.strftime("%Y-%m-%d %H:%M:%S"),
                "marks": ctx.marks,
            },
            indent=1,
        ),
        encoding="utf-8",
    )
    cmd.close()
    if not args.keep:
        browser.stop()
    print(
        f"done: {len(rec.frames)} frames, {total:.1f}s, list={list_path}"
        + (f"  (recorder error: {rec.error})" if rec.error else "")
    )
    return out_dir


# ------------------------------------------------------------------- encode


def _read_timeline(list_path: Path) -> list[tuple[float, float, str]]:
    """Parse an ffconcat list into (start, duration, file name)."""
    files: list[str] = []
    durs: list[float] = []
    for line in list_path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"file '(.+)'", line.strip())
        if match:
            files.append(match.group(1))
            continue
        match = re.match(r"duration ([\d.]+)", line.strip())
        if match:
            durs.append(float(match.group(1)))
    # write_list repeats the last file without a duration so ffconcat honours
    # the final frame's slot - drop that duplicate here
    if len(files) == len(durs) + 1 and files[-1] == files[-2]:
        files.pop()
    if len(files) != len(durs):
        raise SystemExit(f"{list_path}: {len(files)} files vs {len(durs)} durations")
    out: list[tuple[float, float, str]] = []
    start = 0.0
    for name, dur in zip(files, durs):
        out.append((start, dur, name))
        start += dur
    return out


def cut(args: argparse.Namespace) -> None:
    """Write a trimmed ffconcat list that keeps only the given ranges.

    The raw recording holds long static waits (projection spinner, queue
    poll). The GIF should loop the workflow, not the waiting: `--keep`
    takes comma-separated "a-b" seconds ranges of the recording timeline;
    everything else is dropped and the remaining durations are kept as
    captured. The narrated video applies its own, finer trims via
    scenes.json — this cut is for the GIF.
    """
    frames_dir = Path(args.frames)
    timeline = _read_timeline(frames_dir / "list.txt")
    keep: list[tuple[float, float]] = []
    for part in args.keep.split(","):
        a, _, b = part.partition("-")
        keep.append((float(a), float(b)))
    lines = ["ffconcat version 1.0"]
    kept = 0
    for start, dur, name in timeline:
        if any(a <= start < b for a, b in keep):
            lines.append(f"file '{name}'")
            lines.append(f"duration {dur:.3f}")
            kept += 1
    if not kept:
        raise SystemExit("cut kept no frames - check the ranges")
    if lines[-2].startswith("file "):  # repeat the last file so its duration counts
        lines.append(f"file '{lines[-2][len('file '):].strip(chr(39))}'")
    out = frames_dir / args.out
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    total = sum(
        float(line.split()[1]) for line in lines if line.startswith("duration ")
    )
    print(f"cut: kept {kept} frames, {total:.1f}s -> {out}")


def gif_subs(args: argparse.Namespace) -> None:
    """Write an .srt timed to the GIF's cut timeline.

    The GIF is silent, so the cues pace the reader through the same script
    the narration uses: each scene's text is wrapped into <=44-char cues
    (same splitting as the video subtitles) and distributed proportionally
    across the scene's span in the cut GIF.
    """
    sys.path.insert(0, str(ROOT))
    from build_video import _sentences, _wrap

    cfg = json.loads((ROOT / "scenes.json").read_text(encoding="utf-8"))
    durs = json.loads((ROOT / "work" / "durations.json").read_text(encoding="utf-8"))
    keep: list[tuple[float, float]] = []
    for part in args.keep.split(","):
        a, _, b = part.partition("-")
        keep.append((float(a), float(b)))

    def to_gif(t: float) -> float:
        """Raw recording time -> cut GIF time (clamped into the kept ranges)."""
        g = 0.0
        for a, b in keep:
            if t < a:
                return g
            if t <= b:
                return g + (t - a)
            g += b - a
        return g

    def scene_gif_span(scene: dict) -> tuple[float, float] | None:
        t0, t1 = scene["rec_t0"], scene["rec_t1"]
        ranges = scene.get("trim") or [[t0, t1]]
        edges: list[float] = []
        for a, b in ranges:
            lo, hi = max(a, 0.0), b
            for ka, kb in keep:
                ia, ib = max(lo, ka), min(hi, kb)
                if ia < ib:
                    edges += [to_gif(ia), to_gif(ib)]
        if not edges:
            return None
        return min(edges), max(edges)

    def ts(t: float) -> str:
        m, sec = divmod(max(t, 0.0), 60)
        return f"00:{int(m):02d}:{sec:06.3f}".replace(".", ",")

    cues: list[tuple[float, float, str]] = []
    for scene in cfg["scenes"]:
        span = scene_gif_span(scene)
        if span is None:
            continue
        g0, g1 = span
        audio = durs[scene["id"]]
        # the voice starts after the lead-in; cues may not outlive the span
        c0 = min(g0 + 0.35, g1 - 1.0)
        c1 = min(g0 + 0.35 + audio, g1 - 0.2)
        sents = _sentences(scene["text"])
        weights = [len(x) for x in sents]
        total = sum(weights) or 1
        t_cursor = c0
        for sent, weight in zip(sents, weights):
            d = (c1 - c0) * weight / total
            for piece, pa, pb in _wrap(sent, t_cursor, t_cursor + d):
                cues.append((pa, max(pb, pa + 0.9), piece))
            t_cursor += d
    out = Path(args.frames) / args.out
    with out.open("w", encoding="utf-8") as f:
        for i, (a, b, text) in enumerate(cues, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{text}\n\n")
    print(f"gif subs: {len(cues)} cues -> {out}")


def encode(args: argparse.Namespace) -> None:
    """Turn a frames dir into the GIF, walking the quality ladder on size."""
    import imageio_ffmpeg

    frames = Path(args.frames)
    list_path = frames / args.list
    if not list_path.exists():
        raise SystemExit(f"{list_path} missing - run record (and optionally cut) first")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    # the encoder runs with cwd=frames (for the relative srt in the filter
    # string), so every other path must be resolved beforehand
    list_path = (frames / args.list).resolve()
    out = Path(args.out).resolve()
    for step in GIF_LADDER:
        height = round(step["width"] * VIEW_H / VIEW_W / 2) * 2
        filters = [f"fps={step['fps']},scale={step['width']}:{height}:flags=lanczos"]
        if args.subs:
            # burn the cues into the picture (libass); run from the frames dir
            # so the relative srt path stays inside the filter string
            style = (
                "Fontname=Arial,Fontsize=11,PrimaryColour=&H00FFFFFF,"
                "OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=1,"
                "Alignment=2,MarginV=14"
            )
            filters.append(f"subtitles={Path(args.subs).name}:force_style='{style}'")
        filters.append(
            "split[a][b];"
            f"[a]palettegen=max_colors={step['colors']}:stats_mode=diff[p];"
            f"[b][p]paletteuse=dither={step['dither']}:diff_mode=rectangle"
        )
        vf = ",".join(filters)
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-v",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(list_path),
                "-vf",
                vf,
                "-loop",
                "0",
                str(out),
            ],
            check=True,
            cwd=str(frames),
        )
        size_mb = out.stat().st_size / 1e6
        print(
            f"  ladder {step['width']}p/{step['colors']}c/{step['fps']}fps"
            f" -> {size_mb:.1f} MB"
        )
        if size_mb <= GIF_BUDGET_MB:
            print(f"{out}  ({size_mb:.1f} MB)")
            return
    print(f"warning: all ladder steps exceed {GIF_BUDGET_MB} MB", file=sys.stderr)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    rec_p = sub.add_parser("record", help="run a storyboard and capture frames")
    rec_p.add_argument("--url", default="http://localhost:8501")
    rec_p.add_argument("--out", default=None, help="output dir (default work/rec-<ts>)")
    rec_p.add_argument(
        "--storyboard", default="demo", help="storyboard name in storyboard.py"
    )
    rec_p.add_argument("--port", type=int, default=9223, help="CDP port")
    rec_p.add_argument("--edge-path", default=None)
    rec_p.add_argument(
        "--min-gap", type=float, default=0.15, help="frame poll interval"
    )
    rec_p.add_argument("--keep", action="store_true", help="leave the browser running")

    cut_p = sub.add_parser("cut", help="write a trimmed ffconcat list (drop waits)")
    cut_p.add_argument("--frames", required=True, help="recording dir with list.txt")
    cut_p.add_argument(
        "--keep",
        required=True,
        help='comma-separated second ranges, e.g. "0-45,69-121"',
    )
    cut_p.add_argument("--out", default="list_cut.txt", help="list file to write")

    subs_p = sub.add_parser(
        "gif-subs", help="write an .srt timed to the cut GIF (for encode --subs)"
    )
    subs_p.add_argument("--frames", required=True, help="recording frames dir")
    subs_p.add_argument("--keep", required=True, help="the same ranges given to cut")
    subs_p.add_argument(
        "--out", default="list_cut.srt", help="subtitle file to write (frames dir)"
    )

    enc_p = sub.add_parser("encode", help="frames dir -> GIF via the quality ladder")
    enc_p.add_argument("--frames", required=True, help="recording dir with list.txt")
    enc_p.add_argument(
        "--list", default="list.txt", help="ffconcat list to encode (e.g. list_cut.txt)"
    )
    enc_p.add_argument(
        "--subs",
        default=None,
        help="srt to burn into the GIF (e.g. list_cut.srt, next to the list)",
    )
    enc_p.add_argument("--out", default=str(ROOT / "ctbeam_demo.gif"))

    args = ap.parse_args()
    if args.cmd == "record":
        record(args)
    elif args.cmd == "cut":
        cut(args)
    elif args.cmd == "gif-subs":
        gif_subs(args)
    else:
        encode(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
