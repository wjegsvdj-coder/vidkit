"""Align script phrases to a finished voiceover using pause detection + a duration-aware DP.
Usage: python align_voice.py --workdir PROJECT [--wav assets/voice.wav] [--script script_data.py] [--out timeline.json]
No speech recognition needed (works offline). For word-level timing use faster-whisper when online."""
import re, json, subprocess, math, argparse, importlib.util, os
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument("--workdir", default="."); ap.add_argument("--wav", default="assets/voice.wav")
ap.add_argument("--script", default="script_data.py"); ap.add_argument("--out", default="timeline.json")
ARGS = ap.parse_args(); os.chdir(ARGS.workdir)
_spec = importlib.util.spec_from_file_location("script_data", ARGS.script)
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m); SCENES = _m.SCENES
WAV = ARGS.wav
PAUSE = {"long": 1.1, "short": 0.7, "ell": 0.55, "per": 0.5, "breath": 0.4, "scene": 0.6}

def total_dur():
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",WAV]).decode())
T = total_dur()

# ---- parse script into phrase units ----
units = []   # dict(text, scene, motif, big, style, sfx, bnd_after)
for si, (motif, txt) in enumerate(SCENES):
    pending_big, pending_sfx = None, []
    # tokenise: tags / markers / text
    tokens = re.split(r"(<[^>]+>|\{[^}]+\})", txt.replace("\n\n", " <scene> ").replace("\n", " "))
    cur = ""
    def flush(btype):
        global cur, pending_big, pending_sfx
        t = re.sub(r"\s+", " ", cur).strip()
        if t:
            units.append(dict(text=t, scene=si, motif=motif, big=pending_big, sfx=list(pending_sfx), bnd=btype))
            pending_big, pending_sfx = None, []
        elif units and btype:
            # extra pause after an existing unit: keep the longer pause
            if PAUSE[btype] > PAUSE[units[-1]["bnd"] or "per"]: units[-1]["bnd"] = btype
        cur = ""
    for tok in tokens:
        if not tok: continue
        if tok.startswith("<"):
            name = tok.strip("<>").strip()
            flush({"long pause":"long","short pause":"short","breath":"breath","scene":"scene"}.get(name,"short"))
        elif tok.startswith("{"):
            m = re.match(r"\{big=([^;}]+)(?:;(\w+))?\}", tok)
            if m: pending_big = (m.group(1), m.group(2) or "white")
            m = re.match(r"\{sfx=(\w+)\}", tok)
            if m: pending_sfx.append(m.group(1))
        else:
            # split sentences inside plain text
            parts = re.split(r"(\.\.\.|[.?!])", tok)
            for p in parts:
                if p in ("...",): cur += p; flush("ell")
                elif p in (".","?","!"): cur += p; flush("per")
                else: cur += p
    flush("scene")
units = [u for u in units if re.search(r"\w", u["text"])]
for u in units: u["bnd"] = u["bnd"] or "per"
units[-1]["bnd"] = None
N = len(units)
print("units:", N)

# ---- detect silences ----
out = subprocess.run(["ffmpeg","-hide_banner","-i",WAV,"-af","silencedetect=noise=-35dB:d=0.2","-f","null","-"],capture_output=True,text=True).stderr
starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
gaps = []
for i, s in enumerate(starts):
    e = ends[i] if i < len(ends) else T
    gaps.append((s, e))
t0 = gaps[0][1] if gaps and gaps[0][0] < 0.05 else 0.0
t1 = gaps[-1][0] if gaps and gaps[-1][1] >= T - 0.05 else T
inner = [g for g in gaps if g[0] > t0 + 0.05 and g[1] < t1 - 0.05]
G = len(inner); B = N - 1
print(f"speech {t0:.2f}..{t1:.2f}  gaps {G}  boundaries {B}")

chars = np.array([len(re.sub(r"[\s\W_]", "", u["text"])) for u in units], float)
commas = np.array([u["text"].count(",") + u["text"].count("،") for u in units], float)
pauses = np.array([PAUSE[u["bnd"]] for u in units[:-1]])
gs = np.array([a for a, b in inner]); ge = np.array([b for a, b in inner]); gl = ge - gs; gm = (gs + ge) / 2

def solve(r, S=2, wd=3.0, wg=0.35, skip=2.5):
    INF = 1e18
    d = chars / r + 0.3 * commas
    dsum = np.concatenate([[0], np.cumsum(d)])
    f = np.full((B, G), INF); bsk = np.zeros((B, G), int); bmp = np.full((B, G), -1)
    for j in range(B):
        best = np.full(G, INF); sk = np.zeros(G, int); mp = np.full(G, -1)
        gcost = wg * np.abs(gl - pauses[j])
        for s_ in range(S + 1):
            x = j - 1 - s_
            if x < -1: break
            exp_d = dsum[j + 1] - dsum[x + 1]
            if x == -1:
                dur = gs - t0
                cand = wd * np.abs(np.log((np.maximum(dur, 0.05) + 0.2) / (exp_d + 0.2))) + skip * s_
                idx = np.full(G, -1)
            else:
                dur = gs[None, :] - ge[:, None]                     # [m', m]
                valid = dur > 0.05
                lc = wd * np.abs(np.log((np.maximum(dur, 0.05) + 0.2) / (exp_d + 0.2)))
                tot = np.where(valid, f[x][:, None] + lc, INF)
                idx = np.argmin(tot, axis=0); cand = tot[idx, np.arange(G)] + skip * s_
            better = cand < best
            best = np.where(better, cand, best); sk = np.where(better, s_, sk); mp = np.where(better, idx, mp)
        f[j] = best + gcost; bsk[j] = sk; bmp[j] = mp
    # final unit (after last matched boundary) to t1
    bestv, bj, bm = INF, -1, -1
    for j in range(B):
        exp_d = dsum[B + 1] - dsum[j + 1]
        dur = t1 - ge
        lc = wd * np.abs(np.log((np.maximum(dur, 0.05) + 0.2) / (exp_d + 0.2)))
        tot = f[j] + lc + skip * (B - 1 - j)
        m = int(np.argmin(tot))
        if tot[m] < bestv: bestv, bj, bm = tot[m], j, m
    match = {}
    while bj >= 0 and bm >= 0:
        match[bj] = bm
        pj, pm_ = bj - 1 - bsk[bj][bm], bmp[bj][bm]
        bj, bm = pj, pm_
    return match

r = chars.sum() / (t1 - t0 - pauses.sum() - 0.3 * commas.sum())
for it in range(4):
    match = solve(r)
    mj = sorted(match)
    # re-estimate speaking rate from matched stretches
    sp = (t1 - t0) - sum(gl[match[j]] for j in mj) - 0.0
    r = chars.sum() / max(sp - 0.3 * commas.sum(), 1.0)
    print(f"pass {it+1}: matched {len(match)}/{B}, rate {r:.1f} chars/s")

# build boundary times
bs = np.zeros(B); be = np.zeros(B)
mj = sorted(match)
for j in range(B):
    if j in match: bs[j], be[j] = inner[match[j]]
# interpolate unmatched by char proportion between anchors
anchors_x = [-1] + mj + [B]
for a, b in zip(anchors_x[:-1], anchors_x[1:]):
    for j in range(a+1, b):
        left_t = be[a] if a >= 0 else t0
        right_t = bs[b] if b < B else t1
        cl = np.cumsum(chars)[a] if a >= 0 else 0.0
        cr = np.cumsum(chars)[b] if b < B else chars.sum()
        f = (np.cumsum(chars)[j] - cl) / max(cr - cl, 1e-6)
        mid = left_t + f * (right_t - left_t)
        bs[j], be[j] = mid - pauses[j]/2, mid + pauses[j]/2
for i, u in enumerate(units):
    u["start"] = float(be[i-1]) if i > 0 else float(t0)
    u["end"] = float(bs[i]) if i < B else float(t1)
    u["matched"] = (i < B and i in match)
# sanity: monotonic and positive
for u in units:
    if u["end"] < u["start"] + 0.2: u["end"] = u["start"] + 0.2
# quality stats
lg = [gl[match[j]] for j in match if units[j]["bnd"] == "long"]
sh = [gl[match[j]] for j in match if units[j]["bnd"] in ("per","ell")]
print(f"mean matched gap: long-pause {np.mean(lg):.2f}s ({len(lg)}), sentence/ellipsis {np.mean(sh):.2f}s ({len(sh)})")
json.dump(dict(total=T, t0=t0, t1=t1, units=units), open(ARGS.out,"w"), ensure_ascii=False, indent=1)
for u in units[:6] + units[-4:]:
    print(f"{u['start']:7.2f}-{u['end']:7.2f} [{u['motif']}] {u['text'][:50]}")
