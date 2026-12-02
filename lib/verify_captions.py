#!/usr/bin/env python3
"""Whisper QA: jo render me sunai deta hai, use script se milao.

python lib/verify_captions.py <video.mp4> <spec.json> [--model small]
"""
import json
import os
import subprocess
import sys
import tempfile

FF = None


def ffmpeg():
    global FF
    if FF is None:
        import imageio_ffmpeg
        FF = imageio_ffmpeg.get_ffmpeg_exe()
    return FF


def words(s):
    return [w.strip("।,?!.-") for w in s.split() if w.strip("।,?!.-")]


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    video, spec_path = sys.argv[1], sys.argv[2]
    model_size = "small"
    if "--model" in sys.argv:
        model_size = sys.argv[sys.argv.index("--model") + 1]

    wav = os.path.join(tempfile.gettempdir(), "whisper_qa.wav")
    subprocess.run([ffmpeg(), "-y", "-i", video, "-ac", "1", "-ar", "16000", wav,
                    "-loglevel", "error"], check=True)

    from faster_whisper import WhisperModel
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(wav, language="hi", vad_filter=True)
    heard = " ".join(s.text for s in segments)

    spec = json.load(open(spec_path, encoding="utf-8"))
    script = " ".join(sc.get("narration", "") for sc in spec["scenes"])

    hw, sw = words(heard), words(script)
    hs = set(hw)
    covered = sum(1 for w in sw if w in hs)
    print(json.dumps({
        "duration_audio_s": round(info.duration, 1),
        "script_words": len(sw),
        "heard_words": len(hw),
        "script_coverage_pct": round(100 * covered / max(len(sw), 1), 1),
        "heard_sample": " ".join(hw[:24]),
        "script_sample": " ".join(sw[:24]),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
