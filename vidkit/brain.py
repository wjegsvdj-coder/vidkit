"""Content brain — wahi niyam jinse video banti hai.

Sab niyam number me hain, isliye script ko guzaara ja sakta hai, sirf mehsoos nahi kiya ja sakta.

Kya upload hoga
  Sirf horror-suspense-mystery kahaniyan, 7-8 minute, ek episode = ek sawaal.
  Kabhi nahi: gore, bachche ko nuksan, jaanwar par zulm, asli log, dharm ka mazaak,
  moral-story format, Shorts, 10k views se pehle CTA.
"""
import re

FEAR = {
    0: "shaant — roz ka drishya",
    1: "bekarari — kuch theek nahi lag raha",
    2: "dar ka beej — ek cheez galat hai, koi maan nahi raha",
    3: "dar — khatra asli lagne lagta hai (long-form ka target)",
    4: "aatank — kuch bach nahi sakta",
    5: "jhatka — ek hi baar, 2 second se zyada nahi",
}
FEAR_TARGET = 3
FEAR_MAX = 4
BANNED = ["गोर", "खून बह", "बच्चे को मार", "जानवर को मार", "सती", "बलात्कार", "आत्महत्या का तरीका"]

HOOK = {
    "seconds": 3.0,
    "max_words": 12,
    "must_have": ["galat detail (jo honi nahi chahiye thi)", "ek sawaal jo jawab ke bina chhode"],
    "never": ["namaskar / swagat", "channel ka naam", "'aaj hum dekhenge'", "kahani ki shuruaat se pehle ka silsila"],
    "kinds": ["cheez gayab hai", "cheez apni jagah nahi hai", "koi jawab deta hai jo nahi hona chahiye",
              "waqt ulta chal raha hai", "jo mar chuka hai wo wapas aaya"],
}

RETENTION = {
    "cut_seconds": (1.5, 2.5),
    "cut_never_above": 4.0,
    "open_loop_every": (40, 50),
    "min_live_questions": 2,
    "pattern_interrupt_every": (20, 30),
    "interrupt_kinds": ["awaaz ka gap", "roshni ka flicker", "angle badalna", "silence 0.4s", "naya awaaz (whisper)"],
    "viewer_question_every": (60, 90),
    "max_silence": 0.6,
    "narration_coverage": (0.88, 0.92),
    "words_per_second": (2.4, 2.6),
}

END_HOOK = {
    "last_seconds": (12, 20),
    "must": ["naya sawaal", "purana aadha adhoora", "aakhri line 14 shabd se kam"],
    "never_below_10k": ["subscribe bolo", "endcard CTA", "agle video ka link"],
}

SCORE_WEIGHTS = {"hook": 30, "fear": 15, "pacing": 20, "loops": 15, "end": 20}


def fear_allowed(level):
    return level <= FEAR_MAX or level == 5


def check_hook(line, seconds=None):
    w = line.strip().split()
    issues = []
    if seconds is not None and seconds > HOOK["seconds"] + 0.01:
        issues.append(f"hook {seconds:.1f}s ka hai, 3.0s se kam chahiye")
    if len(w) > HOOK["max_words"]:
        issues.append(f"hook me {len(w)} shabd, {HOOK['max_words']} se kam chahiye")
    low = line.lower()
    for bad in ["नमस्कार", "स्वागत", "आज हम", "ramu ka gaon"]:
        if bad in low:
            issues.append(f"hook me '{bad}' nahi hona chahiye")
    if not re.search(r"[?？]|क्या|कौन|क्यों|कहाँ|कब", line):
        issues.append("hook me sawaal nahi hai")
    return issues


def check_pacing(shot_seconds):
    lo, hi = RETENTION["cut_seconds"]
    issues = []
    if shot_seconds > RETENTION["cut_never_above"]:
        issues.append(f"shot {shot_seconds:.1f}s — {RETENTION['cut_never_above']}s se lamba kabhi nahi")
    elif shot_seconds > hi:
        issues.append(f"shot {shot_seconds:.1f}s — {lo}-{hi}s ke andar rakho")
    return issues


def check_script(text, seconds, views=None):
    """Script + timing par poore brain ke niyam. Score 0-100 aur issue list."""
    issues, notes = [], []
    words = len(text.split())
    wps = words / max(seconds, 1)
    lo, hi = RETENTION["words_per_second"]
    if not (lo - 0.15 <= wps <= hi + 0.15):
        issues.append(f"{wps:.2f} shabd/second — {lo}-{hi} chahiye")
    for bad in BANNED:
        if bad in text:
            issues.append(f"banned: '{bad}'")
    q = text.count("?") + text.count("क्या") + text.count("कौन")
    if q < 2:
        issues.append("kam se kam 2 sawaal chahiye (open loops ke liye)")
    if views is not None and views < 10000:
        for bad in END_HOOK["never_below_10k"]:
            if bad in text:
                issues.append(f"views {views}: '{bad}' abhi nahi")
    score = 100
    score -= 30 * any("hook" in i for i in issues)
    score -= 20 * any("shot" in i or "shabd/second" in i for i in issues)
    score -= 15 * any("sawaal" in i for i in issues)
    score -= 10 * len([i for i in issues if i.startswith("banned")])
    return {"score": max(0, score), "words": words, "wps": round(wps, 2),
            "questions": q, "issues": issues, "notes": notes}


def summary():
    """Ek nazar me poora brain."""
    return {
        "content": "horror-suspense-mystery long-form, 7-8 min, ek episode = ek sawaal",
        "fear": {"target": FEAR_TARGET, "max": FEAR_MAX, "scale": FEAR},
        "hook": HOOK,
        "retention": RETENTION,
        "end_hook": END_HOOK,
        "never": ["gore", "bachche/jaanwar par zulm", "asli log", "dharm ka mazaak",
                  "moral-story format", "Shorts", "10k se pehle CTA"],
    }
