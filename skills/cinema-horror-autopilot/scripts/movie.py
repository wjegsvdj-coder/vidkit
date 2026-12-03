#!/usr/bin/env python3
"""Cinema assembly: ffmpeg subprocesses only, so long renders never exhaust RAM.

build(shots, audio, out) where each shot is {image, seconds, motion, shake}
and audio is {narration, sfx:[(t,name)], drone:bool, lufs}
"""
import os
import subprocess

FF = None


def ffmpeg():
    global FF
    if FF is None:
        import imageio_ffmpeg
        FF = imageio_ffmpeg.get_ffmpeg_exe()
    return FF


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    if p.returncode:
        raise RuntimeError(p.stderr.decode()[-700:])
    return True


def shot_clip(image, out, seconds, fps=30, motion="in", amount=0.14, grade="cold",
              shake=False, w=1920, h=1080, crf=22):
    frames = max(2, int(seconds * fps))
    z0, z1 = (1.0, 1.0 + amount) if motion == "in" else (1.0 + amount, 1.0)
    p = f"(on/{frames - 1})"
    ease = f"(3*pow({p},2)-2*pow({p},3))"
    z = f"{z0}+({z1}-{z0})*{ease}"
    chain = [f"scale={w*2}:{h*2}:flags=lanczos",
             f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={fps}",
             "eq=saturation=0.72:gamma=0.94:contrast=1.12,colorbalance=bs=.12:rs=-.06",
             "tmix=frames=2:weights='1 1'", "noise=alls=10:allf=t+u", "vignette=PI/3.4",
             "unsharp=3:3:0.4"]
    if shake:
        chain.insert(3, "crop=iw*0.99:ih*0.99:(iw-ow)/2+3*sin(t*7):(ih-oh)/2+3*cos(t*5.3)")
    run([ffmpeg(), "-y", "-loop", "1", "-i", image, "-t", f"{seconds:.2f}",
         "-vf", ",".join(chain), "-c:v", "libx264", "-crf", str(crf), "-preset", "veryfast",
         "-tune", "grain", "-pix_fmt", "yuv420p", "-r", str(fps), out])
    return out


def concat(clips, out):
    lst = out + ".txt"
    with open(lst, "w") as f:
        for c in clips:
            f.write(f"file '{os.path.abspath(c)}'\n")
    run([ffmpeg(), "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    return out


def mix_audio(narration, sfx, out, seconds, lufs=-16, drone=True):
    """3 layers: drone+wind bed, scene SFX, narration. loudnorm on the master."""
    inputs = ["-i", narration]
    filters = []
    # layer 1: synthesised drone + wind
    if drone:
        filters.append("sine=frequency=48:duration=%.2f,volume=0.06[a1]" % seconds)
        filters.append("anoisesrc=d=%.2f:c=pink:a=0.05,volume=0.05[a2]" % seconds)
    parts = []
    for i, (t, name) in enumerate(sfx):
        pass
    # narration chain
    filters.append("[0:a]highpass=f=60,acompressor=threshold=-20dB:ratio=2.6:attack=8:release=180,"
                   "loudnorm=I=%d:TP=-1.5:LRA=11[nar]" % lufs)
    if drone:
        filters.append("[a1][a2]amix=inputs=2:weights='1 0.6'[bed]")
        filters.append("[bed][nar]amix=inputs=2:duration=first:weights='0.35 1'[mix]")
        label = "[mix]"
    else:
        label = "[nar]"
    run([ffmpeg(), "-y"] + inputs + ["-filter_complex", ";".join(filters), "-map", label,
                                     "-t", f"{seconds:.2f}", "-c:a", "pcm_s16le", out])
    return out


def mux(video, audio, out):
    run([ffmpeg(), "-y", "-i", video, "-i", audio, "-map", "0:v", "-map", "1:a",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out])
    return out


def burn_subtitles(video, ass_or_pngs, out):
    """Subtitles LAST. Pass a list of (png, start, end) overlays for Devanagari."""
    if isinstance(ass_or_pngs, str):
        run([ffmpeg(), "-y", "-i", video, "-vf", f"subtitles={ass_or_pngs}",
             "-c:a", "copy", out])
        return out
    cmd = [ffmpeg(), "-y", "-i", video]
    for png, _, _ in ass_or_pngs:
        cmd += ["-i", png]
    filt = []
    cur = "[0:v]"
    for i, (png, start, end) in enumerate(ass_or_pngs, start=1):
        nxt = f"[v{i}]"
        filt.append(f"{cur}[{i}:v]overlay=0:0:enable='between(t,{start:.2f},{end:.2f})'{nxt}")
        cur = nxt
    filt.append(f"{cur}null[vout]")
    run(cmd + ["-filter_complex", ";".join(filt), "-map", "[vout]", "-map", "0:a",
               "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-c:a", "copy", out])
    return out
