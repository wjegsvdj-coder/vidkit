# vidkit

Code-only video production kit for Hindi story videos. **No AI images, no stock footage, no external audio** — every pixel and every sample is generated in code, so a video costs zero credits and is 100% original (safe for YouTube's inauthentic-content policy).

## What it does

| Module | Job | Tech |
|---|---|---|
| `scenes` | painted village background plates (sky, hills, trees, rain, birds) | numpy + PIL |
| `chars` | painted characters: face, eyes, turban, dhoti, staff, child | PIL |
| `voice` | narration with per-line timings | edge-tts (default) or kokoro |
| `captions` | Devanagari captions, correct matras | HarfBuzz + FreeType -> PNG |
| `audio` | BGM bed, SFX (bell/steps/splash/creak/birds), ducking, master | numpy + soundfile |
| `effects` | smoothstep-eased Ken Burns, motion blur, film grain, vignette, colour grade | ffmpeg filters |
| `edit` | timeline -> per-scene clips -> concat -> mux | ffmpeg |
| `cli` | one command build | argparse |

## Horror pack

`vidkit.horror` adds the horror line on top of the same engine:

* moods `moon fog dark`, dead trees with recursive branches, drifting fog layers, cold moonlight
* silhouettes with faint eye glow, `scare_frame` for a jolt
* grades `cold blood ash`, `flicker()` (light stutter), heavier grain, `vignette=PI/3.4`
* horror audio: `drone`, `whisper`, `heartbeat`, `wind` (plus bell, steps, splash, creak, birds)

```json
{"style": "horror", "mood": "fog", "trees": [[1500, 1010, 3.0]],
 "figures": [[700, 1010, 300, true]], "fog": 0.7,
 "narration": "...", "zoom": "out", "grade": "cold",
 "sfx": [{"name": "heartbeat", "at": 0.2, "gain": 0.28}]}
```

Pacing for horror: cuts every 1.5-2.5s, hook names the wrong thing inside 3s, one scare, one unresolved thread at the end.

## Retention engine

`vidkit.retention` encodes the owner's rules so a script can be checked, not just written:

* 10-beat horror/suspense sheet: hook (wrong detail in 3s), clue, escalation, red herring,
  point of no return, mid-twist at the halfway mark, escalation, false calm, reveal, unresolved.
* `plan(seconds)` returns absolute times per beat, `open_loops()` says when to open a new
  question (every 45s, at least two alive), `SFX_BY_BEAT` maps each beat to its sound.
* `cta_state(views)`: **no CTA below 10k views**, soft CTA 10k-30k, full CTA above 30k.
  `build()` forces `cta:false` and warns if a spec tries to sneak one in early.
* `validate()` flags too few shots, long gaps, premature CTA.

```json
{"pacing": "horror", "views": 4200, "cta": false}
```

## Content brain

`vidkit.brain` is the ruleset the program is judged against — numbers, not vibes.

| Rule | Value |
|---|---|
| Content line | horror-suspense-mystery long-form, 7-8 min, one episode = one question |
| Fear dial | 0-5 scale, target **3**, max **4**, level 5 only once for max 2s |
| Hook | **0-3s**, max **12 words**, must show a wrong detail + an unanswered question; never a greeting, channel name or "aaj hum dekhenge" |
| Hook kinds | thing missing / thing in the wrong place / an answer from nobody / time running backwards / the dead returning |
| Cuts | **1.5-2.5s**, never above **4s** |
| Open loops | new question every **40-50s**, minimum **2** alive |
| Pattern interrupt | every **20-30s**: sound gap, light flicker, angle change, 0.4s silence, whisper |
| Viewer question | every **60-90s** |
| Silence | max **0.6s**; narration covers **88-92%** of runtime |
| Speech rate | **2.4-2.6** words per second |
| End hook | last **12-20s**, a new question, the old one half-open, final line under **14 words** |
| Never | gore, harm to children or animals, real people, mocking religion, moral-story format, Shorts, any CTA below 10k views |

```bash
python -m vidkit brain                     # print every rule
python -m vidkit check examples/suspense.json --seconds 19.5 --views 4200
```

`check` scores a spec 0-100 and exits non-zero below 70, so a weak script cannot slip through.

## Studio audio chain

`audio.master()` runs the mix through a real chain instead of a raw sum:

* high-pass at 55 Hz, low shelf +1.5 dB at 180 Hz
* glue compressor (-20 dB, 2.6:1) so whispers and screams sit together
* room reverb (wet 0.18) for the horror sense of space
* limiter at -1.2 dB, then **pyloudnorm to -16 LUFS** with peak guard
* BGM is ducked by the narration envelope; SFX cues fire per beat

`python -m vidkit remix spec.json` rebuilds only the audio and re-muxes it onto the
existing video, so a mix change costs seconds instead of a re-render.

Tools in use: numpy, PIL, soundfile, ffmpeg (zoompan, tmix, noise, vignette, unsharp,
colorbalance), pedalboard, pyloudnorm, edge-tts, uharfbuzz, freetype, moviepy.

## Install

```bash
pip install -r requirements.txt
```

## Build

```bash
python -m vidkit build examples/demo.json
```

Output is written to `out/` next to the spec (`--work` overrides the scratch folder).

## Spec

```json
{
  "slug": "ep01",
  "out": "out/ep01.mp4",
  "fps": 30,
  "voice": "hi-IN-SwaraNeural",
  "rate": "+0%",
  "engine": "edge",
  "music": 0.22,
  "gap": 0.32,
  "scenes": [
    {
      "mood": "day",
      "trees": [[300, 900, 3.2, [58, 74, 48]]],
      "birds": true,
      "rain": false,
      "cast": [
        {"x": 1180, "y": 1010, "h": 300, "opts": {"staff": true, "beard": true}},
        {"kind": "child", "x": 1420, "y": 1030, "h": 190, "opts": {"frock": [224, 120, 96]}}
      ],
      "narration": "गाँव तीन महीने से प्यासा था।",
      "zoom": "in",
      "grade": "warm",
      "pan": 0.0,
      "motion_blur": true,
      "grain": true,
      "vignette": true,
      "sfx": [{"name": "birds", "at": 0.2, "gain": 0.16}]
    }
  ]
}
```

`mood` is one of `dawn day noon dusk night storm`. `zoom` is `in` or `out`. `grade` is `warm day dusk night cool`. `sfx.name` is one of `bell steps splash creak birds`.

## House rules baked in

* Long-form first: 7-8 minutes needs ~1000-1100 spoken words at 2.4-2.6 words/second.
* A new shot every 3-4 seconds; hook inside the first 3 seconds.
* Captions large, Devanagari shaped properly (libass cannot be trusted with Indic scripts).
* Music sits under the voice, ducked by the narration envelope; SFX only where the story touches something.
* Everything generated here is original, so nothing trips Content ID or the reused-content policy.

## Tests

`examples/demo.json` builds a 3-scene, 12-second proof. A healthy run reports `cues_placed` equal to the number of SFX entries and `seconds` matching the narration length.
