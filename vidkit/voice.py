"""Narration with per-line timings. Engines: edge (default) or kokoro."""
import asyncio
import json
import os
import subprocess

import numpy as np
import soundfile as sf

SR = 24000


def _edge_line(text, voice, rate, out):
    import edge_tts

    async def go():
        c = edge_tts.Communicate(text, voice, rate=rate)
        await c.save(out)

    asyncio.run(go())


def _kokoro_line(text, voice, out, speed=0.95):
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="h")
    chunks = []
    for _, _, audio in pipe(text, voice=voice, speed=speed):
        chunks.append(np.asarray(audio, dtype=np.float32))
    if not chunks:
        raise RuntimeError("kokoro produced no audio")
    sf.write(out, np.concatenate(chunks), 24000)


def _load(path):
    a, sr = sf.read(path, dtype="float32")
    if a.ndim > 1:
        a = a.mean(axis=1)
    if sr != SR:
        n = int(len(a) * SR / sr)
        a = np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a)
    return a


def _trim(a, thresh=0.006, pad=0.05):
    idx = np.where(np.abs(a) > thresh)[0]
    if not len(idx):
        return a
    i0, i1 = max(0, idx[0] - int(pad * SR)), min(len(a), idx[-1] + int(pad * SR))
    return a[i0:i1]


def build(lines, workdir, engine="edge", voice="hi-IN-SwaraNeural", rate="+0%",
          kokoro_voice="hf_alpha", gap=0.30):
    """lines: [{"text","gap"?,"pause"?}] -> (wav path, timings dict, seconds)."""
    os.makedirs(workdir, exist_ok=True)
    parts, timings, cursor = [], {}, 0.0
    for i, ln in enumerate(lines):
        tmp = os.path.join(workdir, f"v{i:03d}.wav")
        if not os.path.exists(tmp):
            if engine == "kokoro":
                _kokoro_line(ln["text"], kokoro_voice, tmp)
            else:
                _edge_line(ln["text"], voice, rate, tmp)
        a = _trim(_load(tmp))
        g = float(ln.get("gap", gap))
        timings[str(i)] = {"start": round(cursor, 3), "dur": round(len(a) / SR, 3), "gap": round(g, 3)}
        parts.append(a)
        parts.append(np.zeros(int(g * SR), dtype=np.float32))
        cursor += len(a) / SR + g
    full = np.concatenate(parts) if parts else np.zeros(SR, dtype=np.float32)
    peak = float(np.abs(full).max()) or 1.0
    full = full / peak * 0.92
    out = os.path.join(workdir, "narration.wav")
    sf.write(out, full.astype(np.float32), SR)
    json.dump(timings, open(os.path.join(workdir, "timings.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    return out, timings, len(full) / SR
