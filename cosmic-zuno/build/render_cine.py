"""Cinematic renderer for Cosmic Zuno videos.

  python3 render_cine.py v1 [--preview] [--sheet]
Env: PIPER_VOICE (guide voice model), RENDER_TMP, LS (length scale),
     VOICE_DIR (optional: folder of scene_XX.wav files in the real channel voice; used instead of Piper).
Outputs to ../out/: <name>.mp4 (final mix), <name>-voice.wav, <name>-music.wav, <name>.srt, <name>-chapters.txt,
     <name>-voice-script.txt (per-scene lines for re-recording).
"""
import math, os, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
VID = sys.argv[1]
PREVIEW = "--preview" in sys.argv; SHEET = "--sheet" in sys.argv
W, H = (960, 540) if (PREVIEW or SHEET) else (1920, 1080)
FPS = 30
import cz_engine as E
E.setup(W, H)
os.environ.setdefault("PIPER_VOICE", "x")
import render_v1 as LEG               # legacy HUD drawing functions + counter/headline styling
LEG.W, LEG.H, LEG.S = W, H, W / 1920; LEG._fc.clear()
CFG = __import__(f"{VID}_config")
import importlib
shots_mod = importlib.import_module(CFG.SHOTS_MODULE); shots_mod.LEG = LEG
OUT = os.path.join(ROOT, "out"); os.makedirs(OUT, exist_ok=True)
TMP = os.environ.get("RENDER_TMP", os.path.join(HERE, "tmp", VID)); os.makedirs(TMP, exist_ok=True)

def narration():
    md = open(os.path.join(ROOT, CFG.MD)).read()
    body = md.split("## Script with visual direction", 1)[1].split("\n---", 1)[0]
    return [ln.strip() for ln in body.splitlines() if ln.strip() and not ln.strip().startswith(("**[", "["))]

def counter(img, rows, t_sec, first):
    d = ImageDraw.Draw(img, "RGBA"); P = E.P
    x0, y0, w, rh = W - P(580), P(40), P(540), P(60)
    shake = flash = 0
    if first and t_sec < 0.9:
        shake = int(P(8) * math.sin(t_sec * 60) * (1 - t_sec / 0.9)); flash = 1 - t_sec / 0.9
    d.rounded_rectangle((x0 + shake, y0, x0 + w + shake, y0 + rh * len(rows) + P(28)), P(16), fill=(0, 0, 0, 150),
                        outline=(255, int(255 * (1 - flash)), int(255 * (1 - flash)), 170), width=P(2))
    for i, (k, v, red) in enumerate(rows):
        y = y0 + P(18) + i * rh
        d.text((x0 + P(28) + shake, y), k, font=E.F(42, "m"), fill=(165, 175, 190))
        d.text((x0 + w - P(28) + shake, y), v, font=E.F(42, "m"), fill=E.RED if (red or flash > 0.25) else E.WHITE, anchor="ra")

def headline(img, txt, t, dur):
    if not txt: return
    d = ImageDraw.Draw(img, "RGBA"); a = E.ease(min(1, t * dur / 0.6)); P = E.P
    y = H - P(140) + int((1 - a) * P(30))
    w = d.textlength(txt, font=E.F(78))
    d.rectangle((P(70), y - P(54), P(78), y + P(54)), fill=E.YEL + (int(255 * a),))
    d.text((P(100), y), txt, font=E.F(78), fill=(255, 255, 255, int(255 * a)), anchor="lm", stroke_width=P(3), stroke_fill=(0, 0, 0, int(160 * a)))

def tag(img, s):
    d = ImageDraw.Draw(img, "RGBA"); d.text((E.P(70), E.P(56)), s, font=E.F(30, "m"), fill=(220, 220, 230, 150))

def render_scene(job):
    i, sc, dur, path, first = job
    kind, head, rows, extra = sc["kind"], sc["head"], sc["rows"], sc.get("ex", {})
    n = int(round(dur * FPS))
    done = path + ".ok"
    if os.path.exists(done) and open(done).read() == str(n): return path   # reuse finished scene
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    fn = shots_mod.SHOTS[kind]
    for f in range(n):
        t = f / max(1, n - 1)
        canvas, hud = fn(t, dur, extra)
        canvas = E.bloom(canvas, 0.7, 0.7); canvas = E.vignette(canvas, 0.5); canvas = E.grain(canvas, f, 0.018)
        img = E.to_img(canvas)
        if hud: hud(img)
        if kind != "end":
            tag(img, CFG.TAG(sc)); counter(img, rows, t * dur, first); headline(img, head, t, dur)
        fade = min(1, f / 8, (n - 1 - f) / 8)
        if fade < 1: img = Image.blend(Image.new("RGB", (W, H)), img, max(0, fade))
        p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode == 0: open(done, "w").write(str(n))
    return path

def wav_dur(p):
    with wave.open(p) as w: return w.getnframes() / w.getframerate()

def sheet():
    tiles = []
    for sc in CFG.SCENES + [CFG.END]:
        canvas, hud = shots_mod.SHOTS[sc["kind"]](0.7, 8.0, sc.get("ex", {}))
        canvas = E.vignette(E.bloom(canvas, 0.7, 0.7), 0.5); img = E.to_img(canvas)
        if hud: hud(img)
        if sc["kind"] != "end": tag(img, CFG.TAG(sc)); counter(img, sc["rows"], 5, False); headline(img, sc["head"], 0.9, 8)
        tiles.append(img.resize((480, 270)))
    cols = 5; rows = (len(tiles) + cols - 1) // cols
    out = Image.new("RGB", (480 * cols, 270 * rows))
    for i, t in enumerate(tiles): out.paste(t, ((i % cols) * 480, (i // cols) * 270))
    path = os.path.join(TMP, "sheet.jpg"); out.save(path, quality=85); print("SHEET", path)

def main():
    paras = narration(); assert len(paras) == len(CFG.SCENES), (len(paras), len(CFG.SCENES))
    if SHEET: sheet(); return
    vdir = os.environ.get("VOICE_DIR")
    scenes = list(enumerate(zip(CFG.SCENES, paras)))
    if PREVIEW: scenes = [scenes[i] for i in CFG.PREVIEW_IDX]
    jobs, srt, chapters, t0, prev = [], [], [], 0.0, None
    with open(os.path.join(OUT, f"{CFG.NAME}-voice-script.txt"), "w") as fh:
        for i, (sc, text) in scenes: fh.write(f"scene_{i:02d}.wav\n{text}\n\n")
    for i, (sc, text) in scenes:
        wav = os.path.join(TMP, f"a{i:02d}.wav")
        src = os.path.join(vdir, f"scene_{i:02d}.wav") if vdir else None
        if src and os.path.exists(src):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ar", "22050", "-ac", "1", wav], check=True)
        elif not os.path.exists(wav):
            subprocess.run([sys.executable, "-m", "piper", "-m", os.environ["PIPER_VOICE"], "-f", wav, "--sentence-silence", "0.35",
                            "--length-scale", os.environ.get("LS", "1.13")], input=text.encode(), check=True, capture_output=True)
        dur = wav_dur(wav) + CFG.PAD
        key = CFG.TAG(sc)
        jobs.append((i, sc, dur, os.path.join(TMP, f"v{i:02d}.mp4"), key != prev))
        if sc.get("ch"): chapters.append((t0, sc["ch"]))
        srt.append((t0 + 0.25, t0 + dur - 0.4, text)); t0 += dur; prev = key
    if not PREVIEW: jobs.append((999, CFG.END, 20.0, os.path.join(TMP, "vend.mp4"), False))
    order = sorted(jobs, key=lambda j: -j[2])
    with Pool(int(os.environ.get("PROCS", "4"))) as pool:
        for pth in pool.imap_unordered(render_scene, order): print("rendered", os.path.basename(pth), flush=True)
    total = sum(j[2] for j in jobs)
    lst = os.path.join(TMP, "audio.txt")
    with open(lst, "w") as fh:
        for j in jobs:
            i, dur = j[0], j[2]; pad = os.path.join(TMP, f"p{i:03d}.wav")
            if i == 999:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", f"{dur:.3f}", pad], check=True)
            else:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(TMP, f"a{i:02d}.wav"), "-af", "adelay=250,apad",
                                "-t", f"{dur:.3f}", "-ar", "22050", "-ac", "1", pad], check=True)
            fh.write(f"file '{pad}'\n")
    vl = os.path.join(TMP, "video.txt")
    with open(vl, "w") as fh:
        for j in jobs: fh.write(f"file '{j[3]}'\n")
    name = CFG.NAME + ("-preview" if PREVIEW else "")
    base = os.path.join(OUT, name)
    # voice stem (loudness-normalised, true-peak limited) and music/ambience stem
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-af", "aresample=48000,highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-16:TP=-3.0:LRA=9,aresample=48000,alimiter=limit=0.7:level=disabled",
                    "-ar", "48000", base + "-voice.wav"], check=True)
    amb = ("sine=f=55:r=48000[s1];sine=f=82.5:r=48000[s2];anoisesrc=c=brown:a=0.5:r=48000[n];"
           "[s1]volume=0.05,tremolo=f=0.1:d=0.6[a];[s2]volume=0.03,tremolo=f=0.13:d=0.7[b];[n]lowpass=f=220,volume=0.05[c];"
           "[a][b][c]amix=inputs=3:normalize=0,afade=t=in:d=3,afade=t=out:st=%.2f:d=4[o]" % (total - 4))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-t", f"{total:.2f}", "-i", "anullsrc=r=48000", "-filter_complex",
                    amb.replace("[s1]", "[s1]", 1), "-map", "[o]", "-t", f"{total:.2f}", base + "-music.wav"], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", vl, "-i", base + "-voice.wav", "-i", base + "-music.wav",
                    "-filter_complex", "[1:a][2:a]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.7:level=disabled[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", base + ".mp4"], check=True)
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    with open(base + ".srt", "w") as fh:
        for k, (a, b, txt) in enumerate(srt, 1): fh.write(f"{k}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")
    with open(base + "-chapters.txt", "w") as fh:
        for a, c in chapters: fh.write(f"{int(a // 60)}:{int(a % 60):02d} {c}\n")
    print("DONE", base + ".mp4", f"{total:.1f}s")

if __name__ == "__main__":
    main()
