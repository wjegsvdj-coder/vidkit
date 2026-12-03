# cinema-horror-autopilot (installed skill)

The owner's packaged `.skill` (uploaded 3 Dec 2026), installed as-is, with a short
"Owner overrides" section appended to `SKILL.md` for this channel.

Pipeline: `align_voice.py` (pause detection + duration-aware DP) -> `make_audio.py`
(drone + timed SFX + sidechain ducking) -> `render_video.py` (procedural Pillow/numpy
renderer, motifs, captions drawn by code) -> `qa_check.py` (streams, duration, loudness,
contact sheet).

Verified in the sandbox on 3 Dec 2026 with the bundled 6.5-minute example script:
19 scenes, 858 words, voice 449s, alignment produced 100% of phrases, audio mixed at
-16 LUFS, 25s smoke render PASS (peak -3.0 dBFS, contact sheet written).

Notes for this channel:
1. The renderer defaults to 1280x720 at 24 fps; this channel needs 1920x1080 at 30 fps,
   so `W, H, FPS` in `scripts/render_video.py` must be raised before a real render.
2. `ffprobe` must exist on the machine (the bundled imageio-ffmpeg only ships ffmpeg).
   `apt-get install -y ffmpeg` fixes it.
3. Shorts routes are disabled for this channel; long-form only.
