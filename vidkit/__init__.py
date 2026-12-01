"""vidkit — code-only video production kit for Hindi story videos.

Modules
  scenes    painted background plates (numpy + PIL, no AI images)
  chars     painted characters (face, turban, dhoti, staff)
  voice     narration with per-line timings (edge-tts or kokoro)
  captions  Devanagari captions (HarfBuzz shaping -> PNG)
  audio     BGM bed, SFX cues, ducking, -16 LUFS master
  effects   ffmpeg looks: eased Ken Burns, motion blur, grain, vignette, grade
  edit      timeline -> clips -> concat -> mux
  cli       `python -m vidkit build spec.json`
"""
__version__ = "1.0.0"
