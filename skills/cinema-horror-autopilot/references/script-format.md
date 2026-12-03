# Script format for `script_data.py`

`SCENES = [(motif, text), ...]` - one tuple per visual scene (an 8-25 s block of narration).

## Tags inside text
- `<short pause>` `<long pause>` `<breath>`: pause markers. Keep them in English even in Hindi text. They are also read by Gemini TTS, so the voice and the alignment agree.
- `...` and `.` `?` `!` split phrases (each phrase becomes one subtitle).
- `{big=TEXT;style}` before a phrase: large on-screen keyword while that phrase is spoken. Styles: `red` (dark red glow), `white`, `small` (lower-third look). Clock times like `2:13` render extra large.
- `{sfx=NAME}` before a phrase: sound at that phrase start. NAME: `ring` (phone), `knock` (3 knocks + screen shake), `heart` (heartbeat), `boom` (impact + shake).

## Motifs (visual per scene)
phone, hum (phone + audio-reactive rings), dark (night room + window), memory (amber flashback), morning (pale window light), clock (red glow, use with `{big=1:50;red}`), stairs (corridor into darkness), drawer (old keypad phone + note), kitchen (blue gas ring + silhouette), warm (amber), outro.

## Rules
- Voice text and script text must be identical to what was spoken, otherwise alignment drifts.
- Put a pause tag after every beat; the aligner snaps phrases to those silences.
- One idea per phrase; no phrase longer than ~25 words.
- Full working example: `example_script_data.py` (a 6.5 min story).
