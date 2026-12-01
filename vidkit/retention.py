"""Retention engine: dar + suspense + mystery ke beats, aur CTA ka niyam.

Owner rules
  * Hook: 3 second me ek galat cheez dikhao (jo honi nahi chahiye thi).
  * Har 40-50 second me ek naya sawaal kholo; kam se kam 2 sawaal hamesha zinda.
  * Red herring ek, mid-twist aadhe par, reveal ke pehle "false calm".
  * Ant adhura — jawab agle episode me.
  * CTA abhi nahi. CTA sirf tab jab views 10k-30k tak pahunchein.
"""
CTA_MIN_VIEWS = 10_000
CTA_STRONG_VIEWS = 30_000

BEATS = [
    ("hook",            0.00, 0.03, "galat detail dikhao, sawaal poochho, jawab mat do"),
    ("normal + clue",   0.03, 0.12, "roz ka drishya, ek cheez badli hui"),
    ("escalation 1",    0.12, 0.24, "kuch aur galat hota hai, log ignore karte hain"),
    ("red herring",     0.24, 0.34, "galat shaq — audience ka dhyaan bhatkao"),
    ("point of no return", 0.34, 0.44, "wapsi ka raasta band"),
    ("mid twist",       0.44, 0.56, "khatra bahar nahi, andar tha"),
    ("escalation 2",    0.56, 0.70, "ab baat personal hai"),
    ("false calm",      0.70, 0.78, "sab theek lagta hai — isliye dar lagta hai"),
    ("reveal",          0.78, 0.90, "sach khulta hai, par aadha"),
    ("unresolved",      0.90, 1.00, "ek naya sawaal chhod kar band karo"),
]

PACING = {
    "horror":   {"cut_s": 2.0, "zoom": 0.18, "grade": "cold"},
    "suspense": {"cut_s": 2.4, "zoom": 0.14, "grade": "ash"},
    "mystery":  {"cut_s": 2.8, "zoom": 0.12, "grade": "cold"},
}

SFX_BY_BEAT = {
    "hook": ["wind", "drone"],
    "normal + clue": ["birds", "steps"],
    "escalation 1": ["creak", "heartbeat"],
    "red herring": ["steps"],
    "point of no return": ["drone", "heartbeat"],
    "mid twist": ["whisper", "bell"],
    "escalation 2": ["heartbeat", "creak"],
    "false calm": ["birds"],
    "reveal": ["whisper", "bell", "drone"],
    "unresolved": ["wind"],
}


def plan(seconds=450):
    """Beat sheet with absolute times for a video of `seconds`."""
    out = []
    for name, a, b, note in BEATS:
        out.append({"beat": name, "from": round(a * seconds, 1), "to": round(b * seconds, 1),
                    "seconds": round((b - a) * seconds, 1), "job": note,
                    "sfx": SFX_BY_BEAT.get(name, [])})
    return out


def open_loops(seconds=450, every=45):
    """Kitne sawaal zinda rakhne hain aur kab naya kholna hai."""
    marks = [round(t, 1) for t in range(3, int(seconds), every)]
    return {"open_new_question_at": marks, "min_live_questions": 2,
            "note": "har mark par ek naya sawaal, aur purana sirf tab band karo jab naya khul jaye"}


def cta_state(views):
    """CTA kab se: 10k-30k views ke baad. Pehle bilkul nahi."""
    if views is None or views < CTA_MIN_VIEWS:
        return {"cta": False, "reason": f"views {views} < {CTA_MIN_VIEWS}: no CTA, end on cliffhanger"}
    if views < CTA_STRONG_VIEWS:
        return {"cta": True, "strength": "soft", "line": "agle episode ka naam bata kar sirf 'milte hain' bolo"}
    return {"cta": True, "strength": "full", "line": "subscribe + comment sawaal"}


def validate(spec, views=None):
    """Spec par retention ke niyam lagao; list of warnings deta hai."""
    warns = []
    scenes = spec.get("scenes", [])
    if not scenes:
        return ["no scenes"]
    if spec.get("cta") and not cta_state(views)["cta"]:
        warns.append("CTA on hai par views abhi 10k se kam — owner rule: CTA band rakho")
    if len(scenes) < 8:
        warns.append(f"sirf {len(scenes)} shots — retention ke liye 3-4s par cut chahiye")
    if spec.get("gap", 0.3) > 0.45:
        warns.append("gap 0.45s se zyada — silence se log nikal jaate hain")
    return warns
