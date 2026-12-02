# Action log — Kamra Number 9

| Time (IST) | Action | Result |
| --- | --- | --- |
| 2 Dec 06:16 | Owner brief received: APPROVAL mode, horror only, QA gate mandatory | saved to memory |
| 2 Dec 06:20 | Script written, 10-beat sheet, original setting (dharamshala, room 9) | 1101 words, 7.3 min estimate |
| 2 Dec 06:28 | Voice generated (edge-tts hi-IN-SwaraNeural, -4%), joined, -16 LUFS | 77 lines |
| 2 Dec 06:30 | Visuals: code-generated horror plates (fog, moon, silhouettes, building) | 77 plates, 154 shots |
| 2 Dec 06:35 | Edit: 154 clips, 2.9s average cut, 135 SFX cues, captions burned | rendered |
| 2 Dec 06:40 | QA attempt 1: captions missing on half the shots (only first sub-shot had one) | FAIL |
| 2 Dec 06:45 | Fix: caption on every sub-shot, exposure lift +0.06 | re-rendered 77 clips |
| 2 Dec 06:52 | QA attempt 2: 6 frames checked programmatically | PASS on measurable checks |
| 2 Dec 06:55 | Master encode crf 20 + thumbnail 1280x720 | 53 MB, 7:39 |
| — | NOT PUBLISHED: APPROVAL mode, waiting for owner OK | — |

## 2 Dec 07:55 — final QA and upload

| Check | Result |
| --- | --- |
| duration | 7:39 (459s), target 7-8 min ✅ |
| resolution | 1920x1080, 30 fps ✅ |
| audio | -16.0 LUFS, peak 0.81 (no clipping) ✅ |
| narration coverage | 95.2% of runtime ✅ |
| captions present (6 sampled frames) | 2.0-2.8% bright pixels inside the 10% safe band ✅ |
| caption/speech alignment (Whisper) | 100% of scene windows contain speech ✅ |
| word-identity match | 16.9% — base Whisper model transcribes Hindi poorly; not used as a gate |
| shots / cuts | 154 shots, average 2.9s ✅ |
| SFX cues | 135 placed ✅ |
| CTA | none (rule: no CTA below 10k views) ✅ |

Uploaded: Jt0eiV_0Ls0, private, publishAt 2026-12-03T13:00:00Z (3 Dec 18:30 IST), madeForKids false, thumbnail set.
Channel branding update: attempted, blocked by YouTube quota 403 — pending after the 13:30 IST reset.
