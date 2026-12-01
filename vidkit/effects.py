"""ffmpeg looks: eased Ken Burns, motion blur, grain, vignette, colour grade."""
FF = None


def ffmpeg_bin():
    global FF
    if FF is None:
        import imageio_ffmpeg
        FF = imageio_ffmpeg.get_ffmpeg_exe()
    return FF


HORROR = {
    "cold":   "eq=saturation=0.72:gamma=0.94:contrast=1.12,colorbalance=bs=.12:rs=-.06",
    "blood":  "eq=saturation=0.86:gamma=0.90:contrast=1.16,colorbalance=rs=.10:bs=-.04",
    "ash":    "eq=saturation=0.55:gamma=0.96:contrast=1.10,colorbalance=bs=.06",
}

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


def flicker(strength=0.10, seed=3):
    """Bijli ki tarah halka kaanpna — horror ka sabse sasta asar."""
    return (f"eq=brightness='0.02*sin(t*37)+{strength}*random(1)'")


def shake(amp=0.010, seed=5):
    """Haath se pakde camera jaisa halka shake (zoompan ke andar)."""
    return (f"crop=iw*{1-amp}:ih*{1-amp}:"
            f"(iw-ow)/2+{amp}*iw*sin(t*7):(ih-oh)/2+{amp}*ih*cos(t*5.3),"
            f"scale=iw/{1-amp}:-1")


def horror_look(grade="cold", motion_blur=True, grain=14, vignette=True, flick=True):
    parts = [HORROR.get(grade, HORROR["cold"])]
    if motion_blur:
        parts.append("tmix=frames=2:weights='1 1'")
    if grain:
        parts.append(f"noise=alls={grain}:allf=t+u")
    if flick:
        parts.append(flicker())
    if vignette:
        parts.append("vignette=PI/3.4")
    parts.append("unsharp=3:3:0.45")
    return ",".join(parts)


def build(filters):
    return ",".join(f for f in filters if f)
