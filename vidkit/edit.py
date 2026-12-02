"""Timeline -> clips -> concat -> mux. ffmpeg for pixels, soundfile for audio."""
import json
import os
import subprocess

from . import audio, captions, effects, horror, inserts, retention, scenes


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
                     moon_at=spec_scene.get("moon", (1500, 280, 90)),
                     building_spec=spec_scene.get("building"))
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


def caption_chunks(text, n):
    """Ek line ko n caption hisson me todo — caption awaaz ke saath badle."""
    w = text.split()
    if n <= 1 or len(w) <= 3:
        return [" ".join(w)] * max(1, n)
    per = max(2, len(w) // n)
    out = []
    i = 0
    while i < len(w):
        out.append(" ".join(w[i:i + per]))
        i += per
    while len(out) < n:
        out.append(out[-1])
    return out[:n]


def caption_png(text, path, w=1920, h=1080, px=64, bottom_frac=0.86):
    """Devanagari caption PNG, 10% safe margins ke andar."""
    from PIL import Image
    import os as _os
    font = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "assets", "NotoSansDevanagari.ttf")
    im = captions.render_caption(text, font, px=px, max_w=int(w * 0.80))
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    canvas.alpha_composite(im, ((w - im.width) // 2, int(h * bottom_frac) - im.height // 2))
    canvas.save(path)
    return path


def render_clip(plate, out, secs, fps=30, zoom="in", amount=0.12, grade="warm", pan=0.0,
                motion_blur=True, grain=True, vignette=True, w=1920, h=1080, crf=22,
                caption=None):
    frames = max(2, int(round(secs * fps)))
    if grade in ("cold", "blood", "ash"):
        look = effects.horror_look(grade, motion_blur, grain=14 if grain else 0, vignette=vignette)
    else:
        look = effects.look(grade, motion_blur, grain, vignette)
    vf = effects.build([effects.ken_burns(zoom, amount, w, h, fps, frames, pan), look])
    if caption:
        cap = caption_png(caption, out.replace(".mp4", "_cap.png"), w=w, h=h)
        _run([effects.ffmpeg_bin(), "-y", "-loop", "1", "-i", plate, "-i", cap,
              "-filter_complex", f"[0:v]{vf}[bg];[bg][1:v]overlay=0:0:format=auto",
              "-t", f"{secs:.2f}", "-c:v", "libx264", "-crf", str(crf), "-preset", "veryfast",
              "-tune", "grain", "-pix_fmt", "yuv420p", "-r", str(fps), out])
        return
    _run([effects.ffmpeg_bin(), "-y", "-loop", "1", "-i", plate, "-t", f"{secs:.2f}",
          "-vf", vf, "-c:v", "libx264", "-crf", str(crf), "-preset", "veryfast", "-tune", "grain",
          "-pix_fmt", "yuv420p", "-r", str(fps), out])


def remix(spec, workdir):
    """Sirf audio dobara banao (studio chain) aur maujooda video par chadha do."""
    timings = json.load(open(os.path.join(workdir, "timings.json"), encoding="utf-8"))
    total = max(t["start"] + t["dur"] + t.get("gap", 0.3) for t in timings.values())
    cues = []
    for i, sc in enumerate(spec["scenes"]):
        t = timings[str(i)]
        for c in sc.get("sfx", []):
            cues.append((t["start"] + float(c.get("at", 0.0)), c["name"], float(c.get("gain", 0.30))))
    mix = os.path.join(workdir, "mix.wav")
    info = audio.master(os.path.join(workdir, "narration.wav"), cues, total, mix,
                        music=spec.get("music", 0.22), reverb=spec.get("reverb", 0.18),
                        lufs=spec.get("lufs", -16.0))
    out = spec.get("out", os.path.join(workdir, "final.mp4"))
    _run([effects.ffmpeg_bin(), "-y", "-i", os.path.join(workdir, "video.mp4"), "-i", mix,
          "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
          "-shortest", out])
    return {"out": out, **info}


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
        if sc.get("insert"):
            plate = sc.get("image") or os.path.join(workdir, f"insert_{i:03d}_{sc['insert']}.png")
            if not os.path.exists(plate):
                inserts.make(sc["insert"], plate)
        else:
            plate = sc.get("image") or make_plate(sc, workdir, i)
        n = max(1, int(sc.get("shots", 1)))
        for k in range(n):
            out = os.path.join(workdir, f"clip{i:03d}_{k}.mp4")
            sub_secs = secs / n
            if os.path.exists(out) and os.path.getsize(out) > 1000:
                clips.append(out); continue   # already rendered
            zoom = sc.get("zoom") or ("in" if (i + k) % 2 == 0 else "out")
            if k:
                zoom = "out" if zoom == "in" else "in"
            pan = sc.get("pan", 0.0) + (0.012 if k % 2 else -0.012)
            render_clip(plate, out, sub_secs, fps=fps, zoom=zoom,
                        amount=sc.get("amount", pace.get("zoom", 0.12)) * (1.0 + 0.25 * k),
                        grade=sc.get("grade", pace.get("grade", "warm")),
                        pan=pan, motion_blur=sc.get("motion_blur", True),
                        grain=sc.get("grain", True), vignette=sc.get("vignette", True),
                        crf=int(spec.get("crf", 22)),
                        caption=(caption_chunks(sc["caption"], n)[k] if sc.get("caption") else None))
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
    lift = spec.get("lift")
    if lift:
        _run([effects.ffmpeg_bin(), "-y", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a",
              "-vf", f"eq=brightness={lift}:gamma=1.04:saturation=1.04",
              "-c:v", "libx264", "-crf", str(spec.get("crf", 22)), "-preset", "veryfast",
              "-c:a", "aac", "-b:a", "192k", "-shortest", out])
    else:
        _run([effects.ffmpeg_bin(), "-y", "-i", silent, "-i", mix, "-map", "0:v", "-map", "1:a",
              "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out])
    warnings = retention.validate(spec, spec.get("views"))
    return {"out": out, "seconds": round(total, 2), "scenes": len(clips),
            "cta": bool(spec.get("cta")), "warnings": warnings, **info}
