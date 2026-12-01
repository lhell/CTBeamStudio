# Updating the demo GIF and the narrated demo video

How to re-record `media/demo/ctbeam_demo.gif` and rebuild the narrated
`media/demo/ctbeam_demo_voiceover.mp4` when the UI has grown new features.
This is the operational guide; the two 2026-11-17 plan documents
(`docs/superpowers/plans/2026-11-17-demo-gif-generation.md` and
`2026-11-17-demo-voiceover-video.md`) hold the original design reasoning and
remain worth reading for the *why* (quality decisions, voice audition,
timing engine). This doc is the *how*.

## Inventory (`media/demo/`)

| File | Role |
|---|---|
| `record_screen.py` | CDP screencast recorder (headless Edge) + GIF encode ladder |
| `storyboard.py` | the choreography: what the recording clicks and when |
| `scenes.json` | **the script** — scene boundaries, subtitles, TTS text |
| `record_voice.py` | scenes.json → one MP3 + word timings per scene |
| `build_video.py` | `sheet` / `preview` / `render` / `subs` / `burn` |
| `audition.py` | five-voice TTS comparison (only needed when re-picking a voice) |
| `work/` | gitignored build area (frames, voice clips, silent renders) |

Pipeline order:

```
storyboard change?  ->  record_screen.py record   ->  frames + list.txt + meta.json (marks)
                    ->  record_screen.py cut      ->  frames/list_cut.txt (waits dropped)
                    ->  record_screen.py gif-subs ->  frames/list_cut.srt (cues on the cut timeline)
                    ->  record_screen.py encode   ->  media/demo/ctbeam_demo.gif
                    ->  pin rec_t0/t1 in scenes.json (from meta.json marks + sheets)
                    ->  record_voice.py           ->  work/voice/*.mp3 + words.json
                    ->  build_video.py preview    ->  animatic check (cards, no screencast)
                    ->  build_video.py render     ->  ctbeam_demo_voiceover.mp4 + .srt
                    ->  build_video.py burn       ->  ctbeam_demo_voiceover_burned.mp4
```

## Prerequisites

- Everything runs **inside the conda env `ctbeamstudio`** (same activation rule
  as tests: `cmd /c "call C:\Users\hellwege\miniforge3\Scripts\activate.bat
  ctbeamstudio && ..."`).
- Tooling deps, installed into `ctbeamstudio` but **not** in `pyproject.toml`
  (they are demo tooling, not project dependencies):
  `pip install edge-tts imageio-ffmpeg websocket-client`.
  `imageio_ffmpeg`'s bundled ffmpeg does all encoding — no system ffmpeg
  needed.
- Microsoft Edge at the well-known install path (or `--edge-path`).
- The app running: `python -m streamlit run src/visualization/app.py
  --server.headless true --server.port 8501` (or `scripts/run_app.cmd`).
- **Warm demo caches**: the first demo-phantom load forward-projects the
  whole phantom (~13-23 s for the head). Pre-warm once so the recording
  shows the fast path users get afterwards:

  ```powershell
  python -c "import sys; sys.path.insert(0, 'src'); from visualization.phantom import DEMO_PHANTOM_LABELS, create_dummy_measured_sinogram; [create_dummy_measured_sinogram(phantom=p) for p in DEMO_PHANTOM_LABELS]"
  ```

## 1. Adapt the storyboard when the UI changed

`storyboard.py` holds the tour as a function `demo(ctx)`. Scenes are marked
with `ctx.mark("S<n>")`; the marks land in the recording's `meta.json` with
capture-relative times and are the ground truth for pinning scenes.json.

Primitives (`ctx.*`): `wait_text` / `wait_text_gone` (Streamlit status and
toast texts), `click_el` (button/tab/radio/expander by text),
`click_checkbox`, `select_option` (Streamlit selectbox), `slider_keys`
(focus thumb + trusted arrow keys, one app rerun per step), `scroll_to_text`
(work for collapsed labels too — it matches `textContent`),
`wheel` (trusted wheel for the sidebar), `cursor`, `sleep`, `mark`.

Rules of thumb learned so far:

- Drive sliders with `slider_keys`, never synthetic drags; leave ≥1 s per
  step so the rerun is done before the next key (keys during a rerun are
  lost).
- Streamlit tabs keep inactive widgets in the DOM; the finders filter by
  visibility, but keep tab switches in the storyboard anyway so clicks are
  shown on camera.
- Toasts auto-dismiss after ~4 s — poll fast (`wait_text` polls at 150 ms).
- Test choreography changes with the cheap smoke board first:
  `python media/demo/record_screen.py record --storyboard smoke`.
- New demo features should enter the storyboard where they fit the workflow
  story, not as a checklist. The 2026-11-27 tour order:
  load demo → 2D scrub → 3D overlay toggle → sinogram tab + level/window →
  sample options → run + queue window → results → projection scrub + row
  sinogram → Kugelwald geometry check (fast second run).

## 2. Record

```powershell
python media\demo\record_screen.py record --storyboard demo --out media\demo\work\rec-demo
```

- Launches a **headless** Edge (no window to keep in the foreground, unlike
  the 2026-11-17 CDP screencast), pins the viewport to 1440×810 via
  `Emulation.setDeviceMetricsOverride` (`--window-size` alone loses pixels
  to window chrome), injects a synthetic cursor overlay + hides the
  Streamlit Deploy/footer chrome, and polls `Page.captureScreenshot` on a
  second CDP session so frames interleave with the actions.
- Output: `frames/*.jpg` (deduplicated), `list.txt` (ffconcat with real
  capture durations), `meta.json` (marks + stats). A failure dumps a PNG +
  body text to `work/debug/` before exiting.
- `--keep` leaves the browser open for iterating on a storyboard.

## 3. Cut the waits and encode the GIF

The raw recording holds long static stretches (forward-projection spinner,
queue poll). The GIF should loop the workflow, not the waiting:

```powershell
python media\demo\record_screen.py cut --frames media\demo\work\rec-final\frames --keep "0-46.5,70.9-94.5,103.5-110.5,116.6-118.49"
python media\demo\record_screen.py gif-subs --frames media\demo\work\rec-final\frames --keep "0-46.5,70.9-94.5,103.5-110.5,116.6-118.49"
python media\demo\record_screen.py encode --frames media\demo\work\rec-final\frames --list list_cut.txt --subs list_cut.srt --out media\demo\ctbeam_demo.gif
```

`cut` writes `list_cut.txt` (seconds ranges of the recording timeline to
KEEP); `gif-subs` writes `list_cut.srt` with the same cues the narration
uses, timed onto the cut timeline (the GIF is silent — the cues pace the
reader); `encode --subs` burns them in with libass, the same style as the
video's `burn`. If the `--keep` ranges are no longer at hand, derive them
from the cut list: the cut keeps whole frames, so the kept raw ranges are the
merged raw spans of the frames named in `list_cut.txt` (match occurrences in
order — deduplicated frames repeat a name). Cue alignment is then off by at
most one frame.

`encode` walks the quality ladder (fps 7/1280/256 colors
first, size budget 32 MB, never below 960 px width or 192 colors) with
`palettegen/paletteuse + sierra2_4a + diff_mode=rectangle` — delta
compression on the mostly static dark UI is cheap, so the first step
normally wins (~4-8 MB). The narrated video applies its own, finer trims
via scenes.json.

QA the GIF before replacing the tracked file: width ≥ 960, 16:9-ish,
frame count plausible for the tour, and 5 spot-checked frames (start, 2D,
3D overlay, sinogram, results) legible and untranslated.

## 4. Pin the scenes and write the script

`scenes.json` per scene: `rec_t0/t1` (seconds in the **raw recording**
timeline — that is what a frames-dir render uses), optional `trim`
`[[a,b], …]` (keep-list for cutting long static waits — beware deduplicated
frames: one still frame can carry seconds of duration and straddle a
boundary, so verify the actual `nat` against the render log), `text`
(subtitles, taken verbatim) and optional `spoken` (TTS spelling; e.g. the
`spoken` "parallel projj" for `parallelproj` — see the 2026-11-17 video
plan for the audition behind that). `gif_t0/t1` are kept equal to `rec_*`;
a GIF-source render would need re-pinning against the cut GIF.

Verify the pinning on contact sheets — the marks are ground truth, this is
the spot check:

```powershell
python media\demo\build_video.py sheet --source media\demo\work\rec-final\frames --every 2
```

Script style: short clauses, present tense, no marketing adjectives. ~2.2
words/s at rate +0%. Cut every sentence that names something not on screen.

## 5. Voice, preview, render

```powershell
python media\demo\record_voice.py            # one MP3 per scene + word timings
python media\demo\build_video.py preview     # animatic: caption cards, no screencast
python media\demo\build_video.py render --source media\demo\work\rec-final\frames
python media\demo\build_video.py burn        # hardsub copy (browsers ignore soft subs)
```

- Audio is the clock: each scene's picture is stretched (max 1.8× — the
  source is ~7-8 fps, beyond that the cursor jumps) or frozen to cover its
  narration; `trim` removes waiting instead of padding.
- Voice: `en-US-MichelleNeural`, rate +0%, loudnorm I=-16 LUFS (rationale
  in the 2026-11-17 video plan). `record_voice.py --only S6,S7` re-records
  a subset.
- Check the preview animatic *before* rendering: narration length vs scene
  length is where timing problems show first.
- Renders are not atomic — run one at a time; a media player holding an
  output file aborts the voice step with a "locked" error (close it).

## 6. QA gates

1. MP4 duration ≈ Σ narration + padding; spot-check frames at each scene
   boundary (extract with ffmpeg, read them).
2. Audio: `volumedetect` mean around −16 to −20 dB, no clipping.
3. `.srt` cue boundaries land on the right sentences (they are aligned
   sentence-by-sentence from the TTS word counts of `spoken`), and every cue
   holds a complete sentence — wrapped to <=60-char lines inside the cue, never
   cut into a fragment of one.
4. Burned copy shows subtitles without player toggles.
5. README still renders the GIF at `width="960"`.

## Git rules

- Tracked: `media/demo/*.py`, `media/demo/scenes.json`,
  `media/demo/ctbeam_demo.gif`, this doc.
- Gitignored: `media/demo/work/`, `media/demo/*.mp4`, `media/demo/*.srt` —
  regenerable build outputs; README cannot link the MP4 (publish as a
  release asset if it should ship to users).
- Never commit data files (`.dcm`, `.npy`, …); the data guard fails CI.
- Stage named files only (`git add <file> …`), never `git add .` (D-27).

## Pitfalls (all seen in real runs)

- `--user-data-dir` must be **absolute** or Edge exits immediately.
- Set the viewport via `Emulation.setDeviceMetricsOverride`; `--window-size`
  alone loses ~26×93 px to window chrome.
- Set `prefers-color-scheme: dark` via `Emulation.setEmulatedMedia`: the app
  has no theme config, so Streamlit follows the browser default, and headless
  defaults to **light** — without the override the demo records the light UI.
- Warm the server before a take (one throwaway smoke run): a freshly started
  app renders its first dark-theme reruns so slowly that slider keys are
  lost and whole scenes collapse into deduplicated stills.
- Collapsed slider labels are invisible to `innerText` — match
  `textContent` (the finders in `record_screen.py` already do).
- Plotly legend items need trusted CDP mouse clicks (plain JS `.click()` is
  unreliable on SVG) — the current storyboard avoids this by toggling the
  "Show projections" checkbox instead; reintroduce `click_at` if legend
  toggles ever come back.
- A slider key during an app rerun is lost — keep ≥1 s between steps.
- The frame poller stops when the renderer stops painting; headless avoids
  the occlusion/lock-screen trap of a visible window.
- Run at most one recorder/render at a time; outputs are not atomic.
- Do not reintroduce `-shortest` into `build_video.py`'s mux: the subtitle
  track ends at the last cue, and `-shortest` then truncates the whole
  output there — it clipped the closing narration (fixed 2026-11-30).
- `render_audio` writes exactly the timeline length (the +1 s allocation
  buffer is clipped before writing); a longer audio track shifts the
  `-shortest`-style truncations into the mux.
