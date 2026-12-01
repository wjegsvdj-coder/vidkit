"""ffmpeg looks: eased Ken Burns, motion blur, grain, vignette, colour grade."""
FF = None


def ffmpeg_bin():
    global FF
    if FF is None:
        import imageio_ffmpeg
        FF = imageio_ffmpeg.get_ffmpeg_exe()
    return FF


GRADE = {
    "warm":  "eq=saturation=1.10:gamma=1.02,colorbalance=rs=.03:bs=-.04",
    "day":   "eq=saturation=1.04",
    "dusk":  "eq=saturation=1.08:gamma=0.97,colorbalance=rs=.05:bs=-.05",
    "night": "eq=saturation=0.92:gamma=0.92,colorbalance=bs=.06",
    "cool":  "eq=saturation=1.02,colorbalance=bs=.04:rs=-.03",
}


def ken_burns(zoom="in", amount=0.12, w=1920, h=1080, fps=30, frames=1, pan=0.0):
    """Smoothstep-eased zoom (linear zoom feels robotic)."""
    z0, z1 = (1.0 + amount, 1.0) if zoom == "out" else (1.0, 1.0 + amount)
    p = f"(on/{max(frames - 1, 1)})"
    ease = f"(3*pow({p},2)-2*pow({p},3))"
    z = f"{z0}+({z1}-{z0})*{ease}"
    x = f"iw/2-(iw/zoom/2)+({pan}*iw*{ease})"
    return (f"scale={int(w*2)}:{int(h*2)}:flags=lanczos,"
            f"zoompan=z='{z}':x='{x}':y='ih/2-(ih/zoom/2)':d=1:s={w}x{h}:fps={fps}")


def look(grade="warm", motion_blur=True, grain=True, vignette=True):
    parts = [GRADE.get(grade, GRADE["warm"])]
    if motion_blur:
        parts.append("tmix=frames=2:weights='1 1'")
    if grain:
        parts.append("noise=alls=6:allf=t+u")
    if vignette:
        parts.append("vignette=PI/5")
    parts.append("unsharp=3:3:0.35")
    return ",".join(parts)


def build(filters):
    return ",".join(f for f in filters if f)
