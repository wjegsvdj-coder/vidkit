#!/usr/bin/env python3
"""Living memory for the horror channel: memory.json with five blocks, append-only history."""
import json
import os
import time

DEFAULT = {
    "channel_profile": {
        "language": "hi", "channel": "KathaSutra",
        "niche": "horror-suspense-mystery long-form",
        "pacing": {"cut_seconds": [1.5, 2.5], "words_per_second": [2.4, 2.6]},
        "voice_cast": {"narrator": "hi-IN-MadhurNeural", "female": "hi-IN-SwaraNeural",
                       "stranger": "hi-IN-MadhurNeural+aecho"},
        "monetisation_safety": ["no gore", "no child harm", "no animal cruelty",
                                "no real crime victims", "no religious mockery"],
        "rules": {"mode": "APPROVAL", "upload_slot_utc": "13:00", "max_uploads_per_day": 1,
                  "lufs": -16, "cta_min_views": 10000, "long_form_only": True},
    },
    "horror_craft_playbook": {
        "retention": ["open loop every 40-50s", "two live questions", "pattern interrupt 20-30s",
                      "false calm before the scare", "unresolved ending"],
        "mystery_rules": ["never open the door after 11:30", "never answer a voice that knows your name",
                          "never look into the well after sunset"],
        "chekhov": ["plant a small object in act 1 and make it the twist",
                    "a rule stated early is broken by someone we trust"],
        "banned_cliches": ["it was all a dream", "the narrator was the ghost from line one",
                           "a sudden unexplained monster", "AI-looking fog wall"],
    },
    "competitor_intel": {"videos": [], "patterns": [], "updated": None},
    "own_analytics": {"videos": [], "updated": None},
    "evolved_rules": [],
    "story_archive": [],
}


def load(path="memory.json"):
    if os.path.exists(path):
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception:
            data = {}
    else:
        data = {}
    for k, v in DEFAULT.items():
        data.setdefault(k, v if not isinstance(v, dict) else dict(v))
    return data


def save(data, path="memory.json"):
    data.setdefault("meta", {})["updated"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return path


def remember_story(data, story):
    """Block a repeat: same setting, twist type or lead name may not come back within 8 episodes."""
    recent = data["story_archive"][-8:]
    for old in recent:
        for field in ("setting", "twist_type", "lead"):
            if story.get(field) and story.get(field) == old.get(field):
                raise ValueError(f"repeat: {field} '{story[field]}' used in episode {old.get('episode')}")
    data["story_archive"].append(story)
    return data


def add_rule(data, rule):
    data["evolved_rules"].append({"rule": rule, "at": time.strftime("%Y-%m-%d")})
    return data


if __name__ == "__main__":
    import sys
    d = load()
    if len(sys.argv) > 2 and sys.argv[1] == "rule":
        add_rule(d, " ".join(sys.argv[2:]))
    save(d)
    print(json.dumps(d, ensure_ascii=False, indent=1)[:600])
