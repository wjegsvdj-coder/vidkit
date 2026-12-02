# Tool library

| Need | Tool | Why |
| --- | --- | --- |
| frames, cuts, encode | **ffmpeg** | zoompan (eased), tmix, noise, vignette, eq, overlay |
| scene art | **numpy + Pillow** | painted plates, fog, silhouettes, characters |
| voice | **edge-tts** (hi-IN-SwaraNeural), fallback **kokoro hf_alpha** | commercial-use neural Hindi |
| captions | **uharfbuzz + freetype-py** | correct Devanagari matras (libass is unreliable) |
| audio mix | **soundfile + numpy** | SFX synthesis, ducking, join |
| mastering | **pedalboard + pyloudnorm** | compressor, reverb, limiter, -16 LUFS |
| caption sync check | **faster-whisper** | transcribe the render, compare with the script |
| timeline | **vidkit/edit.py** | measured voice durations -> clips -> concat -> mux |
| motion (optional) | **Remotion** | only for full character animation, not for horror plates |
| QA | **vidkit check** + frame sampling | hooks, pacing, captions band, loudness, resolution |

Install: `pip install -r requirements.txt` (adds faster-whisper, pedalboard, pyloudnorm).

## Whisper QA

```bash
python lib/verify_captions.py films/kamra9/out/kamra9_master.mp4 films/kamra9/spec.json
```

Prints word-level coverage: how much of the script Whisper actually heard, and the
first place the render and the script disagree. Use it before every upload.
