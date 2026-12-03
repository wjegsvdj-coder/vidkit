---
name: cinema-horror-autopilot
description: End-to-end faceless YouTube horror/mystery production: living memory, 3-pass story engineering, multi-voice narration, licensed visuals, cinema FFmpeg edit, Whisper subtitles last, YouTube Data v3 upload. Use for planning, scripting, rendering or uploading KathaSutra horror long-form.
---

# Cinema Horror Autopilot — KathaSutra build

Owner rules win over anything below. Where this skill and the owner disagree, the owner wins:

| Owner rule | How this skill adapts |
| --- | --- |
| Long-form only, no Shorts | `SHORT` mode is present in code but **disabled**; `--mode long` is the default and only accepted value |
| APPROVAL mode | `upload` always creates a **private** video and never publishes; a publish needs the owner's explicit OK |
| No gore, blood, murder or shock violence | the Green-Dollar shield in Pass 3 hard-blocks it |
| One upload per channel per day, 18:30 IST | `upload` refuses a second upload on the same date and schedules at 13:00Z |
| Loudness | master is **-16 LUFS** (owner standard), not -14 |
| Zero Ramu / moral wording | every title, description and tag is checked before upload |
| Visuals | licensed stock (Openverse/Wikimedia/Pexels) plus code-generated plates, with a licence ledger per asset |

Execution order is fixed: **Voice -> Visuals -> Cinema Edit -> Subtitles Last**.

---

## 1. Living memory (`memory.json`)

`scripts/memory.py` keeps five blocks and never lets a story repeat:

1. `channel_profile` — language `hi`, niche, pacing, voice cast, monetisation safety rules.
2. `horror_craft_playbook` — retention rules, mystery-rule templates, Chekhov's-gun formulas, banned clichés.
3. `competitor_intel` — patterns pulled from YouTube Data API v3 and `yt-dlp --write-auto-sub --skip-download` (structure only, never copied text).
4. `own_analytics` — views, estimatedMinutesWatched, averageViewDuration, averageViewPercentage, subscribersGained.
5. `evolved_rules` + `story_archive` — past settings, locations, twist types and names, so the next episode cannot reuse a shape.

## 2. Three passes before a single line is written

1. **Director blueprint** — authentic setting + 3 sensory details, a mystery rule stated in the first 30s, one Act-1 Chekhov's gun, three escalation beats, a climax twist that pays off the clue, a lingering question, and a 3-voice casting plan (narrator / female / stranger).
2. **Audio-first script** — short breathless lines, `...` for breath, SFX tags, shot types. No "Namaskar doston", no "Ek samay ki baat hai".
3. **Ruthless critic gate** — four scores out of 10 (cold-open hook, suspense pacing, twist payoff, Green-Dollar compliance). Below 8, rewrite. Any banned element, reject.

## 3. Four production stages

1. **Voice first** — `edge-tts` `hi-IN-MadhurNeural` at -8% / -4Hz for narrator, `hi-IN-SwaraNeural` for female, `kokoro` optional with edge fallback; `aecho` + pitch drop for the stranger; exact durations from `ffprobe` lock every shot length (max 10-14s long-form).
2. **Visuals** — Pexels (if `PEXELS_API_KEY`), else Openverse (CC, no key), else Wikimedia Commons (CC/PD), else a code-painted plate. Every download is logged with source, licence and page URL in `assets/ledger.json`. Thumbnail is never a raw image: dark gradient plus 2-4 bold Devanagari words.
3. **Cinema assembly** — 2x upscale before `zoompan` (kills jitter), alternate in/out, cold grade, vignette, grain, 0.4s shake and dip-to-black on twists; three audio layers (drone + wind at -24dB, scene SFX on timestamps, narration), `loudnorm` to -16 LUFS. FFmpeg subprocesses, not moviepy, so a 30-minute render cannot run out of RAM.
4. **Subtitles last** — one subtitle track built from Whisper word timings or TTS boundaries, burned onto the finished master so transitions never chop text. Devanagari is rendered as PNG overlays (HarfBuzz), because libass drops matras.

## 4. Commands

```bash
python scripts/main.py blueprint --out work/blueprint.json --premise "purana dharamshala"
python scripts/main.py script   --blueprint work/blueprint.json --out work/script.json
python scripts/main.py voice    --script work/script.json --work work/audio
python scripts/main.py visuals  --script work/script.json --work work/images
python scripts/main.py assemble --script work/script.json --work work --out out/episode.mp4
python scripts/main.py subs     --script work/script.json --work work
python scripts/main.py qa       --video out/episode.mp4 --script work/script.json
python scripts/main.py upload   --video out/episode.mp4 --title "..." --approval
```

`--approval` means: create it private and stop. Publishing needs the owner's word in chat.

## 5. Security

No key in code, ever. `GEMINI_API_KEY`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, `PEXELS_API_KEY` come from the environment only; GitHub Actions passes them as secrets. `skills/security/scan.py` in the vidkit repo blocks a push that contains one.
