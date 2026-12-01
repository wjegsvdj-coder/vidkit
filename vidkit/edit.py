"""Timeline -> clips -> concat -> mux. ffmpeg for pixels, soundfile for audio."""
import json
import os
import subprocess

from . import audio, effects, horror, retention, scenes


def _run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode()[-800:])


def make_plate(spec_scene, workdir, idx):
    path = os.path.join(workdir, f"plate{idx:03d}.png")
    if os.path.exists(path):
        return path
    if spec_scene.get("style") == "horror":
        horror.plate(path, mood=spec_scene.get("mood", "moon"), seed=spec_scene.get("seed", 11 + idx),
                     trees=spec_scene.get("trees", ()), figures=spec_scene.get("figures", ()),
                     fog_density=spec_scene.get("fog", 0.55),
                     moon_at=spec_scene.get("moon", (1500, 280, 90)))
        return path
    im = scenes.plate(path, mood=spec_scene.get("mood", "day"),
                      seed=spec_scene.get("seed", 7 + idx),
                      trees=spec_scene.get("trees", ()),
                      rain=spec_scene.get("rain", False),
                      birds=spec_scene.get("birds", False))
    from PIL import ImageDraw
    from . import chars
    d = ImageDraw.Draw(im)
    for c in spec_scene.get("cast", []):
        if c.get("kind") == "child":
            chars.child(d, c["x"], c["y"], c["h"], **{k: tuple(v) for k, v in c.get("opts", {}).items() if k in ("skin", "frock")})
        else:
            opts = {k: tuple(v) if isinstance(v, list) else v for k, v in c.get("opts", {}).items()}
            chars.person(d, c["x"], c["y"], c["h"], **opts)
    im.save(path)
    return path


def render_clip(plate, out, secs, fps=30, zoom="in", amount=0.12, grade="warm", pan=0.0,
                motion_blur=True, grain=True, vignette=True, w=1920, h=1080):
    frames = max(2, int(round(secs * fps)))
    if grade in ("cold", "blood", "ash"):
        look = effects.horror_look(grade, motion_blur, grain=14 if grain else 0, vignette=vignette)
    else:
        look = effects.look(grade, motion_blur, grain, vignette)
    vf = effects.build([effects.ken_burns(zoom, amount, w, h, fps, frames, pan), look])
    _run([effects.ffmpeg_bin(), "-y", "-loop", "1", "-i", plate, "-t", f"{secs:.2f}",
          "-vf", vf, "-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-tune", "grain",
          "-pix_fmt", "yuv420p", "-r", str(fps), out])


def build(spec, workdir):
    """spec: {scenes:[{image|mood, narration, caption, zoom, grade, secs?}], out, fps?}"""
    os.makedirs(workdir, exist_ok=True)
    fps = spec.get("fps", 30)
    pace = retention.PACING.get(spec.get("pacing", ""), {})
    if spec.get("cta") and not retention.cta_state(spec.get("views"))["cta"]:
        spec["cta"] = False          # owner rule: 10k views se pehle CTA nahi
    lines = [{"text": s["narration"], "gap": s.get("gap", 0.32)} for s in spec["scenes"]]
    from . import voice
    narr_path, timings, total = voice.build(
        lines, workdir, engine=spec.get("engine", "edge"),
        voice=spec.get("voice", "hi-IN-SwaraNeural"),
        rate=spec.get("rate", "+0%"), kokoro_voice=spec.get("kokoro_voice", "hf_alpha"),
        gap=spec.get("gap", 0.32))

    clips, cues = [], []
    for i, sc in enumerate(spec["scenes"]):
        t = timings[str(i)]
        secs = t["dur"] + t.get("gap", 0.3)
        plate = sc.get("image") or make_plate(sc, workdir, i)
        out = os.path.join(workdir, f"clip{i:03d}.mp4")
        render_clip(plate, out, secs, fps=fps, zoom=sc.get("zoom", "in" if i % 2 == 0 else "out"),
                    amount=sc.get("amount", pace.get("zoom", 0.12)),
                    grade=sc.get("grade", pace.get("grade", "warm")),
                    pan=sc.get("pan", 0.0), motion_blur=sc.get("motion_blur", True),
                    grain=sc.get("grain", True), vignette=sc.get("vignette", True))
        clips.append(out)
        for c in sc.get("sfx", []):
            cues.append((t["start"] + float(c.get("at", 0.0)), c["name"], float(c.get("gain", 0.30))))

    lst = os.path.join(workdir, "clips.txt")
    with open(lst, "w") as f:
        for c in clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    silent = os.path.join(workdir, "video.mp4")
    _run([effects.ffmpeg_bin(), "-y", "-f", "concat", "-safe", "0", "-i", lst,
          "-c", "copy", silent])

    mix = os.path.join(workdir, "mix.wav")
    info = audio.master(narr_path, cues, total, mix, music=spec.get("music", 0.22))

    out = spec.get("out", os.path.join(workdir, "final.mp4"))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    _run([effects.ffmpeg_bin(), "-y", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a",
          "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out])
    warnings = retention.validate(spec, spec.get("views"))
    return {"out": out, "seconds": round(total, 2), "scenes": len(clips),
            "cta": bool(spec.get("cta")), "warnings": warnings, **info}
