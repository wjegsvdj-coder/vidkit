"""BGM bed + SFX cues + ducking + master. All synthesised in code, no external audio."""
import numpy as np
try:
    import soundfile as sf
except Exception:  # libsndfile missing on a bare runner: only fail when audio is actually used
    sf = None

SR = 24000


def _t(sec):
    return np.arange(int(sec * SR)) / SR


def _env(n, a=0.01, r=0.08):
    e = np.ones(n, dtype=np.float32)
    ia, ir = max(1, int(a * SR)), max(1, int(r * SR))
    e[:ia] = np.linspace(0, 1, ia)
    e[-ir:] = np.linspace(1, 0, ir)
    return e


def bell(dur=1.6, f0=880.0):
    t = _t(dur)
    sig = sum(np.sin(2 * np.pi * f0 * m * t) * (0.5 ** i) for i, m in enumerate([1, 2.01, 3.02, 4.1]))
    return (sig * np.exp(-3.2 * t) * _env(len(t), 0.002, 0.3)).astype(np.float32) * 0.6


def steps(dur=1.2):
    t = _t(dur)
    r = np.random.default_rng(3)
    sig = np.zeros_like(t)
    for k in range(3):
        i = int((0.12 + k * 0.34) * SR)
        n = int(0.09 * SR)
        seg = r.normal(0, 1, n) * np.exp(-28 * _t(0.09)) * 0.5
        sig[i:i + n] += seg[:len(sig[i:i + n])]
    return (sig * 0.7).astype(np.float32)


def splash(dur=1.1):
    t = _t(dur)
    r = np.random.default_rng(5)
    return ((r.normal(0, 1, len(t)) * np.exp(-6 * t)) * _env(len(t), 0.005, 0.2) * 0.5).astype(np.float32)


def creak(dur=1.3):
    t = _t(dur)
    f = 180 + 90 * np.sin(2 * np.pi * 1.6 * t)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-2.6 * t) * _env(len(t), 0.02, 0.2) * 0.45).astype(np.float32)


def birds(dur=2.0):
    t = _t(dur)
    sig = np.zeros_like(t)
    for f0, at in ((2400, 0.1), (2900, 0.6), (2100, 1.2)):
        n = int(0.16 * SR)
        i = int(at * SR)
        seg = np.sin(2 * np.pi * f0 * _t(0.16)) * np.exp(-18 * _t(0.16))
        sig[i:i + n] += seg[:len(sig[i:i + n])] * 0.25
    return sig.astype(np.float32)


def bgm(dur):
    """I - vi - IV - V pad loop, gentle."""
    chords = [(261.6, 329.6, 392.0), (220.0, 261.6, 329.6), (174.6, 220.0, 261.6), (196.0, 246.9, 293.7)]
    out = np.zeros(int(dur * SR) + SR, dtype=np.float32)
    bar = 4.0
    for i in range(int(np.ceil(dur / bar))):
        start = int(i * bar * SR)
        seg_t = _t(bar)
        seg = sum(np.sin(2 * np.pi * f * seg_t) * 0.18 for f in chords[i % len(chords)])
        seg *= np.minimum(1, seg_t / 0.6) * np.minimum(1, (bar - seg_t) / 0.8)
        end = min(len(out), start + len(seg))
        out[start:end] += seg[:end - start].astype(np.float32)
    return (out[:int(dur * SR)] * 0.5).astype(np.float32)


def drone(dur=4.0, f0=48.0):
    t = _t(dur)
    sig = (np.sin(2*np.pi*f0*t) * 0.5 + np.sin(2*np.pi*f0*1.5*t) * 0.28
           + np.sin(2*np.pi*f0*2.02*t) * 0.14)
    trem = 0.7 + 0.3*np.sin(2*np.pi*0.18*t)
    return (sig * trem * _env(len(t), 0.4, 0.8) * 0.5).astype(np.float32)


def whisper(dur=1.8):
    r = np.random.default_rng(17)
    t = _t(dur)
    noise = r.normal(0, 1, len(t))
    band = np.convolve(noise, np.hanning(9)/4.5, mode="same")
    mod = 0.5 + 0.5*np.sin(2*np.pi*3.2*t + np.sin(2*np.pi*0.7*t))
    return (band * mod * _env(len(t), 0.15, 0.5) * 0.5).astype(np.float32)


def heartbeat(dur=1.6):
    t = _t(dur)
    sig = np.zeros_like(t)
    for at, g in ((0.0, 1.0), (0.28, 0.7)):
        i = int(at*SR); n = int(0.18*SR)
        seg = np.sin(2*np.pi*62*_t(0.18)) * np.exp(-16*_t(0.18)) * g
        sig[i:i+n] += seg[:len(sig[i:i+n])]
    return (sig * 0.9).astype(np.float32)


def wind(dur=3.0):
    r = np.random.default_rng(23)
    t = _t(dur)
    noise = r.normal(0, 1, len(t))
    band = np.convolve(noise, np.hanning(31)/15.5, mode="same")
    gust = 0.45 + 0.55*np.abs(np.sin(2*np.pi*0.22*t))
    return (band * gust * _env(len(t), 0.5, 0.9) * 0.6).astype(np.float32)


SFX = {"drone": drone, "whisper": whisper, "heartbeat": heartbeat, "wind": wind, "bell": bell, "steps": steps, "splash": splash, "creak": creak, "birds": birds}


def _duck(narr):
    env = np.abs(narr)
    a, r = np.exp(-1 / (0.02 * SR)), np.exp(-1 / (0.45 * SR))
    out = np.zeros_like(env)
    p = 0.0
    for i, v in enumerate(env):
        p = a * p + (1 - a) * v if v > p else r * p + (1 - r) * v
        out[i] = p
    q = np.percentile(out, 95) or 1.0
    return np.clip(out / q, 0, 1)


def _polish(mix, sr, reverb=0.18, lufs=-16.0):
    """Studio chain: high-pass, glue compressor, small room reverb, limiter, LUFS target."""
    try:
        from pedalboard import (Pedalboard, HighpassFilter, Compressor, Reverb,
                                Limiter, LowShelfFilter)
        board = Pedalboard([
            HighpassFilter(cutoff_frequency_hz=55),
            LowShelfFilter(cutoff_frequency_hz=180, gain_db=1.5),
            Compressor(threshold_db=-20, ratio=2.6, attack_ms=8, release_ms=180),
            Reverb(room_size=0.42, damping=0.72, wet_level=reverb, dry_level=1.0 - reverb * 0.35),
            Limiter(threshold_db=-1.2, release_ms=90),
        ])
        mix = board(mix.astype(np.float32), sr)
        if mix.ndim > 1:
            mix = mix.mean(axis=0)
    except Exception:
        pass
    try:
        import pyloudnorm as pyln
        meter = pyln.Meter(sr)
        loud = meter.integrated_loudness(mix)
        if np.isfinite(loud):
            mix = pyln.normalize.loudness(mix, loud, lufs)
    except Exception:
        pass
    peak = float(np.abs(mix).max()) or 1.0
    if peak > 0.97:
        mix = mix / peak * 0.97
    return mix.astype(np.float32)


def master(narration_path, cues, dur, out_path, music=0.22, sfx_gain=0.30,
           reverb=0.18, lufs=-16.0):
    if sf is None:
        raise RuntimeError("soundfile/libsnfile missing: pip install soundfile (needs libsndfile1)")
    narr, sr = sf.read(narration_path, dtype="float32")
    if narr.ndim > 1:
        narr = narr.mean(axis=1)
    n = len(narr)
    bed = bgm(dur)
    bed = np.pad(bed, (0, max(0, n - len(bed))))[:n]
    duck = _duck(narr)
    mix = narr + bed * (music * (1 - 0.62 * duck))
    placed = 0
    for at, name, gain in cues:
        fn = SFX.get(name)
        if not fn:
            continue
        s = fn()
        i0 = int(at * SR)
        i1 = min(n, i0 + len(s))
        if i1 <= i0:
            continue
        seg = s[:i1 - i0].copy()
        f = min(len(seg), int(0.04 * SR))
        seg[:f] *= np.linspace(0, 1, f)
        seg[-f:] *= np.linspace(1, 0, f)
        mix[i0:i1] += seg * gain * (sfx_gain / 0.30)
        placed += 1
    mix = _polish(mix, SR, reverb=reverb, lufs=lufs)
    sf.write(out_path, mix.astype(np.float32), SR)
    return {"seconds": round(n / SR, 2), "cues_placed": placed, "lufs": lufs}
