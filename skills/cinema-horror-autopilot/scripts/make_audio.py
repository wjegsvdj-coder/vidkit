"""Synthesize drone + SFX and mix: voice (loudnorm) + drone with sidechain ducking + timed SFX.
Usage: python make_audio.py --workdir PROJECT   (needs assets/voice.wav and timeline.json) -> out/audio.m4a"""
import json, subprocess, os, argparse
_ap = argparse.ArgumentParser(); _ap.add_argument("--workdir", default="."); ARGS = _ap.parse_args()
os.chdir(ARGS.workdir); os.makedirs("out", exist_ok=True)
TL = json.load(open("timeline.json")); T = TL["total"]; LEN = T + 3.5
def ff(args): subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + args, check=True)
def synth(out, expr, d, af="anull"):
    ff(["-f", "lavfi", "-i", f"aevalsrc='{expr}':d={d}:s=44100", "-af", af, out])
os.makedirs("assets", exist_ok=True)
synth("assets/ring.wav", "0.35*(sin(2*PI*440*t)+sin(2*PI*480*t))*(0.6+0.4*sin(2*PI*20*t))*(lt(mod(t,2),0.4)+gt(mod(t,2),0.6)*lt(mod(t,2),1.0))", 3.4, "lowpass=f=3200,volume=0.9")
kn = "+".join(f"gte(t,{o})*sin(2*PI*95*(t-{o}))*exp(-30*(t-{o}))" for o in (0, 0.55, 1.1))
synth("assets/knock.wav", f"0.9*({kn})", 2.0, "lowpass=f=900")
hb = "+".join(f"gte(t,{o})*sin(2*PI*52*(t-{o}))*exp(-16*(t-{o}))*{a}" for o, a in ((0,1),(0.28,0.7),(1.1,1),(1.38,0.7),(2.2,1),(2.48,0.7)))
synth("assets/heart.wav", f"0.9*({hb})", 3.2, "lowpass=f=300")
synth("assets/boom.wav", "sin(2*PI*60*t)*exp(-6*t)", 1.2, "volume=1.5")
drone = ("0.22*sin(2*PI*55*t)+0.14*sin(2*PI*82.41*t+0.8*sin(2*PI*0.05*t))+0.08*sin(2*PI*110.4*t)*(0.55+0.45*sin(2*PI*0.09*t))"
         "+0.05*sin(2*PI*164.8*t)*(0.5+0.5*sin(2*PI*0.037*t))+0.05*sin(2*PI*58.27*t)*(0.4+0.6*sin(2*PI*0.06*t))")
synth("assets/bgm.wav", drone, int(LEN) + 2, "lowpass=f=500")
ev = []
for u in TL["units"]:
    for s in u["sfx"]: ev.append((u["start"] + 0.05, s))
files = {"ring": "assets/ring.wav", "knock": "assets/knock.wav", "heart": "assets/heart.wav", "boom": "assets/boom.wav"}
vol = {"ring": 0.55, "knock": 0.9, "heart": 0.8, "boom": 0.8}
inputs = ["-i", "assets/voice.wav", "-i", "assets/bgm.wav"]
chain = [f"[0:a]highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11,apad=pad_dur=8,asplit=2[v1][v2]",
         f"[1:a]volume=0.8,afade=t=in:d=4,afade=t=out:st={LEN-6:.2f}:d=6[b]",
         "[b][v2]sidechaincompress=threshold=0.02:ratio=12:attack=30:release=1200:makeup=1[bd]"]
labels = ["[v1]", "[bd]"]
for i, (t, name) in enumerate(ev):
    inputs += ["-i", files[name]]; k = i + 2; ms = int(t * 1000)
    chain.append(f"[{k}:a]adelay={ms}|{ms},volume={vol[name]}[s{k}]"); labels.append(f"[s{k}]")
chain.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=longest,alimiter=limit=0.95,atrim=0:{LEN:.2f},asetpts=PTS-STARTPTS[out]")
ff(inputs + ["-filter_complex", ";".join(chain), "-map", "[out]", "-ac", "2", "-c:a", "aac", "-b:a", "192k", "out/audio.m4a"])
print("sfx events:", [(round(t, 1), n) for t, n in ev]); print("audio length target", round(LEN, 1))
