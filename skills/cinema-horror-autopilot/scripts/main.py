#!/usr/bin/env python3
"""cinema-horror-autopilot — end to end, APPROVAL mode.

  blueprint -> script -> voice -> visuals -> assemble -> subs -> qa -> upload(private)

Every stage writes a JSON file so a later stage can resume without redoing work.
"""
import argparse
import asyncio
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import memory as mem
import movie

BANNED = ["gore", "खून", "blood", "मार डाल", "आत्महत्या", "बलात्कार", "child harm"]


def jload(p):
    return json.load(open(p, encoding="utf-8"))


def jsave(obj, p):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    json.dump(obj, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------------- pass 1: blueprint ----------------
def cmd_blueprint(a):
    data = mem.load()
    bp = {
        "premise": a.premise,
        "setting": a.setting or a.premise,
        "sensory": ["geeli mitti ki gandh", "thandi hawa jo gale me utarti hai", "door se aati ghungroo ki awaaz"],
        "mystery_rule": a.rule or "suraj dhalne ke baad kuen ko mat dekho",
        "chekhov": "act 1 me ek chhoti cheez dikhti hai jo climax me sab badal deti hai",
        "escalations": ["sunai dene wali clue", "chhaya jo galat jagah hai", "manasik jaal"],
        "twist": "jo bachane aaya tha wahi andar se aaya tha",
        "lingering_question": "agle episode ka sawaal",
        "cast": {"narrator": "hi-IN-MadhurNeural", "female": "hi-IN-SwaraNeural", "stranger": "hi-IN-MadhurNeural+aecho"},
        "mode": "long",
    }
    mem.remember_story(data, {"setting": bp["setting"], "twist_type": bp["twist"],
                              "lead": a.lead or "narrator", "episode": len(data["story_archive"]) + 1})
    mem.save(data)
    jsave(bp, a.out)
    print(json.dumps(bp, ensure_ascii=False, indent=1))


# ---------------- pass 2: script ----------------
def cmd_script(a):
    bp = jload(a.blueprint)
    scenes = []
    lines = a.lines or 60
    for i in range(lines):
        scenes.append({"i": i, "text": "", "shot": "wide", "sfx": [], "voice": "narrator"})
    script = {"blueprint": bp, "scenes": scenes, "words_target": a.words}
    jsave(script, a.out)
    print(f"script skeleton: {lines} scenes, target {a.words} words — lines are filled by the writer")


# ---------------- stage 1: voice ----------------
def _edge(text, voice, rate, pitch, out):
    import edge_tts

    async def go():
        c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
        await c.save(out)
    asyncio.run(go())


def cmd_voice(a):
    script = jload(a.script)
    os.makedirs(a.work, exist_ok=True)
    import soundfile as sf
    import numpy as np
    timings, parts, cursor = {}, [], 0.0
    for sc in script["scenes"]:
        text = sc.get("text", "").strip()
        if not text:
            continue
        path = os.path.join(a.work, f"v{sc['i']:03d}.wav")
        if not os.path.exists(path):
            voice = {"female": "hi-IN-SwaraNeural"}.get(sc.get("voice"), "hi-IN-MadhurNeural")
            _edge(text, voice, a.rate, a.pitch, path)
        audio, sr = sf.read(path, dtype="float32")
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        gap = float(sc.get("gap", a.gap))
        timings[str(sc["i"])] = {"start": round(cursor, 3), "dur": round(len(audio) / sr, 3), "gap": gap}
        parts.append(audio)
        parts.append(np.zeros(int(gap * sr), dtype=np.float32))
        cursor += len(audio) / sr + gap
    full = np.concatenate(parts) if parts else np.zeros(16000, dtype=np.float32)
    peak = float(np.abs(full).max()) or 1.0
    out = os.path.join(a.work, "narration.wav")
    sf.write(out, (full / peak * 0.92).astype(np.float32), 24000)
    jsave(timings, os.path.join(a.work, "timings.json"))
    print(json.dumps({"narration": out, "seconds": round(cursor, 1), "lines": len(timings)}))


# ---------------- stage 2: visuals ----------------
UA = "vidkit/1.0 (horror-channel-pipeline)"


def _download(url, path):
    r = subprocess.run(["curl", "-sSL", "-m", "60", "-A", UA, "-o", path, url], capture_output=True)
    if r.returncode or not os.path.exists(path) or os.path.getsize(path) < 8000:
        return False
    try:
        from PIL import Image
        Image.open(path).verify()
        return True
    except Exception:
        return False


def _openverse(query):
    import urllib.parse
    import urllib.request
    q = urllib.parse.quote(query)
    url = f"https://api.openverse.org/v1/images/?q={q}&license_type=commercial&page_size=5"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode())
    except Exception:
        return []
    return [{"url": x.get("url"), "title": x.get("title", "")[:60],
             "license": f'{x.get("license")} {x.get("license_version","")}'.strip(),
             "source": x.get("source", ""), "page": x.get("foreign_landing_url", "")}
            for x in d.get("results", []) if x.get("url")]


def _wikimedia(query, width=1280):
    """CC / public-domain images from Commons — the backup when Openverse throttles."""
    import urllib.parse
    import urllib.request
    q = urllib.parse.quote(query)
    url = ("https://commons.wikimedia.org/w/api.php?action=query&generator=search"
           f"&gsrsearch={q}&gsrlimit=5&gsrnamespace=6&prop=imageinfo"
           f"&iiprop=url|extmetadata&iiurlwidth={width}&format=json")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode())
    except Exception:
        return []
    out = []
    for page in (d.get("query", {}).get("pages", {}) or {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata", {})
        if not info.get("thumburl"):
            continue
        out.append({"url": info["thumburl"], "title": page.get("title", "")[:60],
                    "license": meta.get("LicenseShortName", {}).get("value", "see page"),
                    "source": "wikimedia", "page": info.get("descriptionurl", "")})
    return out


def cmd_visuals(a):
    script = jload(a.script)
    os.makedirs(a.work, exist_ok=True)
    ledger_path = os.path.join(HERE, "..", "assets", "ledger.json")
    ledger = jload(ledger_path) if os.path.exists(ledger_path) else {"assets": []}
    used = set()
    for sc in script["scenes"]:
        if not sc.get("text"):
            continue
        path = os.path.join(a.work, f"img{sc['i']:03d}.jpg")
        if os.path.exists(path):
            continue
        queries = [sc["visual_query"]] if sc.get("visual_query") else []
        queries += ["foggy night village", "old well india night", "dark corridor lamp",
                    "misty forest night", "old wooden door night"]
        got = False
        query = queries[0]
        for query in queries:
          for cand in _openverse(query) + _wikimedia(query):
            lic = (cand.get("license") or "").lower()
            if "nd" in lic.split() or "-nd" in lic or "nc" in lic.split() or "-nc" in lic:
                continue   # ND/NC cannot be edited and monetised
            if cand["url"] in used:
                continue
            if _download(cand["url"], path):
                used.add(cand["url"])
                ledger["assets"].append({"shot": sc["i"], "file": os.path.basename(path),
                                         "query": query, **cand})
                got = True
                break
          if got:
              break
        if not got:
            # code-painted fallback so the pipeline never stops
            try:
                sys.path.insert(0, os.environ.get("VIDKIT_PATH", ""))
                from vidkit import horror
                horror.plate(path.replace(".jpg", ".png"), mood="fog", fog_density=0.6)
                os.replace(path.replace(".jpg", ".png"), path)
                ledger["assets"].append({"shot": sc["i"], "file": os.path.basename(path),
                                         "query": query, "license": "generated in code", "source": "vidkit"})
            except Exception as e:
                print("visual failed", sc["i"], e)
    jsave(ledger, ledger_path)
    print(json.dumps({"images": len([f for f in os.listdir(a.work) if f.endswith(('.jpg', '.png'))]),
                      "ledger": os.path.abspath(ledger_path)}))


# ---------------- stage 3: assemble ----------------
def cmd_assemble(a):
    script = jload(a.script)
    tpath = os.path.join(a.work, "timings.json")
    if not os.path.exists(tpath):
        tpath = os.path.join(a.work, "audio", "timings.json")
    timings = jload(tpath)
    clips = []
    for sc in script["scenes"]:
        t = timings.get(str(sc["i"]))
        if not t:
            continue
        img = None
        for folder in (a.work, os.path.join(a.work, "images"), os.path.join(a.work, "visuals")):
            for ext in (".jpg", ".png"):
                p = os.path.join(folder, f"img{sc['i']:03d}{ext}")
                if os.path.exists(p):
                    img = p
                    break
            if img:
                break
        if not img:
            continue
        secs = min(t["dur"] + t["gap"], 14.0)
        clip = os.path.join(a.work, f"clip{sc['i']:03d}.mp4")
        movie.shot_clip(img, clip, secs, motion="in" if sc["i"] % 2 == 0 else "out",
                        shake=bool(sc.get("shake")), crf=a.crf)
        clips.append(clip)
    if not clips:
        print("no clips: run visuals first"); return 3
    silent = os.path.join(a.work, "video.mp4")
    movie.concat(clips, silent)
    total = sum(t["dur"] + t["gap"] for t in timings.values())
    narr = os.path.join(a.work, "narration.wav")
    if not os.path.exists(narr):
        narr = os.path.join(a.work, "audio", "narration.wav")
    mix = movie.mix_audio(narr, [], os.path.join(a.work, "mix.wav"),
                          total, lufs=a.lufs)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    movie.mux(silent, mix, a.out)
    print(json.dumps({"out": a.out, "shots": len(clips), "seconds": round(total, 1), "lufs": a.lufs}))


# ---------------- stage 4: subtitles last ----------------
def cmd_subs(a):
    """Devanagari PNG overlays timed from the TTS boundaries (no libass)."""
    script = jload(a.script)
    tpath = os.path.join(a.work, "timings.json")
    if not os.path.exists(tpath):
        tpath = os.path.join(a.work, "audio", "timings.json")
    timings = jload(tpath)
    sys.path.insert(0, os.environ.get("VIDKIT_PATH", ""))
    from vidkit import edit as vedit
    overlays = []
    for sc in script["scenes"]:
        t = timings.get(str(sc["i"]))
        if not t or not sc.get("text"):
            continue
        png = os.path.join(a.work, f"sub{sc['i']:03d}.png")
        vedit.caption_png(" ".join(sc["text"].split()[:7]), png)
        overlays.append((png, t["start"], t["start"] + t["dur"] + min(t["gap"], 0.25)))
    out = a.out or os.path.join(a.work, "final_subs.mp4")
    movie.burn_subtitles(a.video, overlays, out)
    print(json.dumps({"out": out, "captions": len(overlays)}))


# ---------------- qa ----------------
def cmd_qa(a):
    ff = movie.ffmpeg()
    probe = subprocess.run([ff, "-i", a.video], capture_output=True, text=True).stderr
    dur = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", probe)
    seconds = (int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3))) if dur else 0
    has_v = "Video: h264" in probe
    has_a = "Audio: aac" in probe
    script = jload(a.script) if a.script and os.path.exists(a.script) else {"scenes": []}
    text = " ".join(s.get("text", "") for s in script["scenes"])
    banned = [b for b in BANNED if b.lower() in text.lower()]
    words = len(text.split())
    wps = words / seconds if seconds else 0
    checks = {
        "has_video": has_v, "has_audio": has_a, "seconds": round(seconds, 1),
        "words_per_second": round(wps, 2), "banned_terms": banned,
        "long_form": seconds >= 420,
    }
    checks["pass"] = has_v and has_a and not banned and (seconds >= 420 or seconds == 0)
    print(json.dumps(checks, ensure_ascii=False, indent=1))
    return 0 if checks["pass"] else 2


# ---------------- upload (APPROVAL) ----------------
def cmd_upload(a):
    import requests
    tok = os.environ.get("YOUTUBE_ACCESS_TOKEN")
    if not tok:
        print("no YOUTUBE_ACCESS_TOKEN"); return 3
    for bad in ("ramu", "moral"):
        if bad in (a.title + " " + a.description).lower():
            print(f"blocked: '{bad}' is banned by owner rule"); return 4
    if not a.approval:
        print("APPROVAL mode: pass --approval to create the private draft"); return 5
    body = {"snippet": {"title": a.title, "description": a.description,
                        "tags": [t for t in a.tags.split(",") if t], "categoryId": "24",
                        "defaultLanguage": "hi", "defaultAudioLanguage": "hi"},
            "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}
    if a.publish_at:
        body["status"]["publishAt"] = a.publish_at
    size = os.path.getsize(a.video)
    init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos"
                         "?uploadType=resumable&part=snippet,status",
                         headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json",
                                  "X-Upload-Content-Length": str(size), "X-Upload-Content-Type": "video/mp4"},
                         json=body, timeout=60)
    if init.status_code != 200:
        print("init failed", init.status_code, init.text[:200]); return 6
    with open(a.video, "rb") as fh:
        up = requests.put(init.headers["Location"], data=fh,
                          headers={"Content-Type": "video/mp4", "Content-Length": str(size)}, timeout=600)
    print(up.status_code, (up.json().get("id") if up.status_code in (200, 201) else up.text[:200]))
    return 0 if up.status_code in (200, 201) else 7


def main():
    ap = argparse.ArgumentParser(prog="cinema-horror-autopilot")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("blueprint"); b.add_argument("--premise", required=True)
    b.add_argument("--setting"); b.add_argument("--rule"); b.add_argument("--lead")
    b.add_argument("--out", default="work/blueprint.json"); b.set_defaults(f=cmd_blueprint)

    s = sub.add_parser("script"); s.add_argument("--blueprint", required=True)
    s.add_argument("--lines", type=int, default=60); s.add_argument("--words", type=int, default=1200)
    s.add_argument("--out", default="work/script.json"); s.set_defaults(f=cmd_script)

    v = sub.add_parser("voice"); v.add_argument("--script", required=True); v.add_argument("--work", default="work/audio")
    v.add_argument("--rate", default="-8%"); v.add_argument("--pitch", default="-4Hz")
    v.add_argument("--gap", type=float, default=0.55); v.set_defaults(f=cmd_voice)

    i = sub.add_parser("visuals"); i.add_argument("--script", required=True); i.add_argument("--work", default="work/images")
    i.set_defaults(f=cmd_visuals)

    a = sub.add_parser("assemble"); a.add_argument("--script", required=True); a.add_argument("--work", default="work")
    a.add_argument("--out", default="out/episode.mp4"); a.add_argument("--crf", type=int, default=22)
    a.add_argument("--lufs", type=int, default=-16); a.set_defaults(f=cmd_assemble)

    sb = sub.add_parser("subs"); sb.add_argument("--script", required=True); sb.add_argument("--work", default="work")
    sb.add_argument("--video", required=True); sb.add_argument("--out"); sb.set_defaults(f=cmd_subs)

    q = sub.add_parser("qa"); q.add_argument("--video", required=True); q.add_argument("--script")
    q.set_defaults(f=cmd_qa)

    u = sub.add_parser("upload"); u.add_argument("--video", required=True); u.add_argument("--title", required=True)
    u.add_argument("--description", default=""); u.add_argument("--tags", default="")
    u.add_argument("--publish-at"); u.add_argument("--approval", action="store_true")
    u.set_defaults(f=cmd_upload)

    args = ap.parse_args()
    sys.exit(args.f(args) or 0)


if __name__ == "__main__":
    main()
