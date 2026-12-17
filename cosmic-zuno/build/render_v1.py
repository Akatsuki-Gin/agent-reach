"""Render Video 1 ("Gravity Doubles Every 24 Hours. When Do You Die?").

Narration: Piper TTS (en_US-ryan-high). Visuals: procedural motion graphics drawn with PIL,
piped to ffmpeg. Output: ../out/video-01.mp4 plus captions (.srt).
Usage: python3 render_v1.py [--preview]   (preview = first 3 scenes at 640x360)
"""
import math, os, random, re, subprocess, sys, wave, json
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "out"); os.makedirs(OUT, exist_ok=True)
TMP = os.environ.get("RENDER_TMP", os.path.join(HERE, "tmp")); os.makedirs(TMP, exist_ok=True)
VOICE = os.environ["PIPER_VOICE"]
PREVIEW = "--preview" in sys.argv
W, H = (640, 360) if PREVIEW else (1920, 1080)
FPS = 30
S = W / 1920  # scale factor
FB = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FM = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
if not os.path.exists(FM):
    FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
_fc = {}
def F(size, mono=False):
    k = (size, mono)
    if k not in _fc: _fc[k] = ImageFont.truetype(FM if mono else FB, max(8, int(size * S)))
    return _fc[k]
def P(v): return int(v * S)
def ease(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)
YEL, WHITE, RED, ORANGE, BLUE = (255, 214, 0), (245, 245, 245), (235, 40, 30), (255, 140, 20), (80, 160, 255)

# ---------------------------------------------------------------- narration
def narration():
    md = open(os.path.join(ROOT, "video-01-gravity-doubles-FINAL.md")).read()
    body = md.split("## Script with visual direction", 1)[1].split("\n---", 1)[0]
    paras = []
    for ln in body.splitlines():
        ln = ln.strip()
        if not ln or ln.startswith("**[") or ln.startswith("["): continue
        paras.append(ln)
    return paras

# (kind, headline, day, extra)
SCENES = [
    ("earth_calm", "GRAVITY ×2 EVERY 24 HOURS", 0, {"ch": "The stakes"}),
    ("premise", "EARTH'S MASS ×2 PER DAY", 0, {}),
    ("rules", "THE RULES", 0, {}),
    ("iss_fall", "ISS: 5 MINUTES", 0, {}),
    ("iss_fall", "7.7 km/s ISN'T ENOUGH", 1, {"ch": "Day 1: 2x gravity, and the space station falls"}),
    ("crew", "CREW: STILL WEIGHTLESS", 1, {}),
    ("satellites", "SATELLITES FALL", 1, {}),
    ("gps", "GPS GOES BLIND", 1, {}),
    ("weight", "70 kg FEELS LIKE 140 kg", 1, {}),
    ("drop", "EVERYTHING FALLS FASTER", 1, {"g": 2}),
    ("plane", "+41% TAKEOFF SPEED", 1, {}),
    ("moon_far", "THE MOON: NOT MOVING… YET", 1, {}),
    ("greyout", "BLACKOUT AT 4–5 g", 2, {"ch": "Day 2: 4x gravity, and you can't stand up"}),
    ("flat", "8 BILLION PEOPLE LIE DOWN", 2, {}),
    ("drop", "A TRIP = A FALL OFF A ROOF", 2, {"g": 4}),
    ("diver", "4 atm = 30 m UNDERWATER", 2, {}),
    ("gauge", "OXYGEN LIMIT 1.6 — YOU: 1.7", 3, {"ch": "Day 3: 8x gravity, and oxygen becomes poison"}),
    ("ribs", "×8 ON EVERY BREATH", 3, {}),
    ("speculative", "MOST HUMANS DON'T SURVIVE", 3, {}),
    ("atmos", "ABOVE 3 km: THINNER THAN EVEREST", 3, {}),
    ("moon_approach", "THE MOON: 84,000 km", 3, {"moon": "84,000 km"}),
    ("moon_orbits", "EACH DOUBLING, A STEEPER FALL", 3, {"moon": "84,000 km"}),
    ("collapse", "BUILDINGS FAIL", 4, {"moon": "84,000 km", "ch": "Day 4: 16x gravity, and the Moon breaks"}),
    ("gauge", "OXYGEN: 3.4× — DOUBLE THE LIMIT", 4, {"moon": "84,000 km", "val": 3.4, "max": 4.0}),
    ("moon_roche", "INSIDE THE ROCHE LIMIT", 4, {"moon": "13,000 km"}),
    ("tidal_arrows", "NEAR SIDE PULLED HARDER", 4, {"moon": "13,000 km"}),
    ("moon_break", "THE MOON BREAKS", 4, {"moon": "DESTROYED"}),
    ("debris", "THE SKY FALLS", 5, {"moon": "DESTROYED", "ch": "Day 5: 32x gravity, and the sky falls"}),
    ("speedbars", "60+ km/s IMPACTS", 5, {"moon": "DESTROYED"}),
    ("energy", "> 10,000× BOIL ALL OCEANS", 5, {"moon": "DESTROYED"}),
    ("molten", "EARTH MELTS", 6, {"moon": "DESTROYED", "ch": "Day 6: 64x gravity, and Earth melts"}),
    ("theia", "BORN IN A COLLISION", 6, {"moon": "DESTROYED"}),
    ("tower", "THINNER AIR THAN EVEREST", 6, {"moon": "DESTROYED"}),
    ("molten", "HEAVIER AIR THAN VENUS", 7, {"moon": "DESTROYED", "ch": "Day 7: 128x gravity"}),
    ("weight", "70 kg → 9 TONNES", 7, {"moon": "DESTROYED", "w": ("70 kg", "→ 9 tonnes")}),
    ("bacteria", "BACTERIA: 403,627 × g", 7, {"moon": "DESTROYED"}),
    ("bacteria", "SMALL = STRONG", 7, {"moon": "DESTROYED"}),
    ("molten", "…BUT NOT THE MOON", 7, {"moon": "DESTROYED"}),
    ("timeline", "THE VERDICT", 7, {"moon": "DESTROYED", "ch": "Verdict"}),
    ("timeline", "THE AIR GOT US FIRST", 7, {"moon": "DESTROYED", "hl": 1}),
    ("question", "", 7, {"moon": "DESTROYED"}),
    ("venus", "NEXT: 30 DAYS ON VENUS", 7, {"moon": "DESTROYED"}),
]

# ---------------------------------------------------------------- assets
def make_earth(size, seed=3, molten=0.0):
    random.seed(seed)
    im = Image.new("RGBA", (size, size), (20, 70, 160, 255))
    land = Image.new("L", (size, size), 0); ld = ImageDraw.Draw(land)
    for _ in range(60):
        x, y = random.randint(0, size), random.randint(0, size); r = random.randint(size // 25, size // 8)
        ld.ellipse((x - r, y - r, x + r, y + r), fill=255)
    land = land.filter(ImageFilter.GaussianBlur(size // 60)).point(lambda v: 255 if v > 140 else 0)
    im.paste(Image.new("RGBA", (size, size), (40, 120, 60, 255)), (0, 0), land)
    cl = Image.new("L", (size, size), 0); cd = ImageDraw.Draw(cl)
    for _ in range(40):
        x, y = random.randint(0, size), random.randint(0, size)
        cd.ellipse((x - size // 10, y - size // 40, x + size // 10, y + size // 40), fill=random.randint(60, 140))
    cl = cl.filter(ImageFilter.GaussianBlur(max(1, size // 80)))
    im.paste(Image.new("RGBA", (size, size), (255, 255, 255, 255)), (0, 0), cl)
    if molten > 0:
        lava = Image.new("RGBA", (size, size), (255, 90, 10, 255)); ldr = ImageDraw.Draw(lava)
        for _ in range(120):
            x, y = random.randint(0, size), random.randint(0, size); r = random.randint(size // 60, size // 15)
            ldr.ellipse((x - r, y - r, x + r, y + r), fill=(random.randint(120, 200), 20, 0, 255))
        lava = lava.filter(ImageFilter.GaussianBlur(size // 100))
        im = Image.blend(im, lava, molten)
    sh = Image.new("L", (size, size), 0); sd = ImageDraw.Draw(sh)
    for i in range(size):
        sd.line((i, 0, i, size), fill=int(max(0, min(200, (i - size * 0.5) / (size * 0.5) * 200))))
    im = Image.composite(Image.new("RGBA", (size, size), (0, 0, 12, 255)), im, sh)
    mask = Image.new("L", (size, size), 0); ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0)); out.paste(im, (0, 0), mask)
    if molten > 0:
        g = Image.new("RGBA", (int(size * 1.3),) * 2, (0, 0, 0, 0))
        ImageDraw.Draw(g).ellipse((0, 0, g.width - 1, g.height - 1), fill=(255, 80, 0, int(140 * molten)))
        g = g.filter(ImageFilter.GaussianBlur(size // 12))
        g.paste(out, ((g.width - size) // 2,) * 2, out); return g
    return out

def make_moon(size):
    random.seed(11)
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size - 1, size - 1), fill=(190, 190, 185, 255))
    for _ in range(25):
        x, y = random.randint(size // 8, size * 7 // 8), random.randint(size // 8, size * 7 // 8); r = random.randint(size // 30, size // 9)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 150, 145, 255))
    return im

STAR = None; ASSETS = {}
def assets():
    global STAR
    if STAR is None:
        random.seed(1); STAR = Image.new("RGB", (W, H), (3, 3, 10)); d = ImageDraw.Draw(STAR)
        for _ in range(int(900 * S * S) + 200):
            b = random.randint(70, 255); x, y = random.randint(0, W), random.randint(0, H)
            d.point((x, y), fill=(b, b, b))
            if random.random() < 0.05: d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=(b, b, b))
        for key, fn in [("earth", lambda: make_earth(P(620))), ("earth_big", lambda: make_earth(P(1100))),
                        ("earth_small", lambda: make_earth(P(300))), ("moon", lambda: make_moon(P(160))),
                        ("molten", lambda: make_earth(P(620), molten=0.85))]:
            ASSETS[key] = fn()
    return STAR

def paste_c(img, sprite, cx, cy):
    img.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), sprite)

def text_c(d, xy, txt, size, fill=WHITE, anchor="mm", stroke=None, mono=False):
    d.text(xy, txt, font=F(size, mono), fill=fill, anchor=anchor,
           stroke_width=P(stroke if stroke is not None else size / 14), stroke_fill=(0, 0, 0))

# ---------------------------------------------------------------- overlays
GRAV = lambda day: 2 ** day
def counter(img, day, extra, t_scene, first_of_day):
    d = ImageDraw.Draw(img, "RGBA")
    rows = [("DAY", str(day)), ("GRAVITY", f"{GRAV(day)}x"), ("AIR", f"{GRAV(day)} atm")]
    if "moon" in extra: rows.append(("MOON", extra["moon"]))
    x0, y0, w, rh = W - P(560), P(40), P(520), P(62)
    shake = 0; flash = 0
    if first_of_day and t_scene < 0.9:
        shake = int(P(8) * math.sin(t_scene * 60) * (1 - t_scene / 0.9)); flash = 1 - t_scene / 0.9
    d.rounded_rectangle((x0 + shake, y0, x0 + w + shake, y0 + rh * len(rows) + P(30)), P(18), fill=(0, 0, 0, 160),
                        outline=(255, int(255 * (1 - flash)), int(255 * (1 - flash)), 200), width=P(3))
    for i, (k, v) in enumerate(rows):
        y = y0 + P(20) + i * rh
        col = RED if (v == "DESTROYED" or (flash > 0.2 and k != "DAY" and k != "MOON")) else WHITE
        d.text((x0 + P(30) + shake, y), k, font=F(44, True), fill=(170, 170, 170))
        d.text((x0 + w - P(30) + shake, y), v, font=F(44, True), fill=col, anchor="ra")

def headline(img, txt, t, dur):
    if not txt: return
    d = ImageDraw.Draw(img, "RGBA")
    a = ease(min(1, t * dur / 0.6))
    y = H - P(150) + int((1 - a) * P(40))
    text_c(d, (P(80), y), txt, 86, fill=YEL + (int(255 * a),), anchor="lm")

def chapter_tag(img, day):
    d = ImageDraw.Draw(img, "RGBA")
    d.text((P(80), P(60)), f"COSMIC ZUNO  ·  DAY {day}", font=F(34, True), fill=(200, 200, 200, 150))

# ---------------------------------------------------------------- scene renderers
def r_earth_calm(img, d, t, dur):
    e = ASSETS["earth"]; paste_c(img, e, W * 0.5 + P(40) * t, H * 0.52)

def r_premise(img, d, t, dur):
    r_earth_calm(img, d, t, dur)
    n = int(len("EARTH'S MASS ×2 EVERY 24 h") * min(1, t * 2))
    text_c(d, (W * 0.36, H * 0.17), "EARTH'S MASS ×2 EVERY 24 h"[:n], 64)
    if t > 0.5: text_c(d, (W * 0.36, H * 0.24), "speculative premise", 40, fill=YEL)

def r_iss_fall(img, d, t, dur):
    cx, cy = W * 0.45, H * 0.55; e = ASSETS["earth"]; paste_c(img, e, cx, cy)
    R = e.width / 2; ro = R * 1.25
    d.ellipse((cx - ro, cy - ro, cx + ro, cy + ro), outline=(120, 200, 255, 120), width=P(3))
    # new ellipse: apoapsis ro at top, periapsis ro/3 (inside Earth)
    a = ro * 2 / 3; c = ro - a; b = math.sqrt(a * a - c * c)
    k = ease(t / 0.6)
    pts = []
    for i in range(0, 361, 4):
        th = math.radians(i)
        pts.append((cx + b * math.sin(th), (cy - ro / 3) - a * math.cos(th)))
    pts = pts[: max(2, int(len(pts) * 0.5 * k))]
    if len(pts) > 1: d.line(pts, fill=RED, width=P(6))
    px, py = pts[-1]
    if math.hypot(px - cx, py - cy) < R and k > 0.5:
        text_c(d, (px, py - P(40)), "IMPACT", 44, fill=ORANGE)
        d.ellipse((px - P(20), py - P(20), px + P(20), py + P(20)), fill=ORANGE)
    else:
        d.rectangle((px - P(14), py - P(6), px + P(14), py + P(6)), fill=WHITE)
        d.rectangle((px - P(30), py - P(3), px + P(30), py + P(3)), fill=(150, 180, 255))

def r_satellites(img, d, t, dur):
    cx, cy = W * 0.45, H * 0.55; e = ASSETS["earth"]; paste_c(img, e, cx, cy); R = e.width / 2
    random.seed(5)
    for i in range(14):
        ang = random.uniform(0, 2 * math.pi); r0 = R * random.uniform(1.15, 1.6); start = random.uniform(0, 0.7)
        k = ease((t - start) / 0.3); r = r0 - (r0 - R) * k
        x, y = cx + r * math.cos(ang), cy + r * math.sin(ang)
        col = ORANGE if k >= 1 else WHITE
        d.ellipse((x - P(7), y - P(7), x + P(7), y + P(7)), fill=col)

def figure(d, x, y, scale=1.0, col=WHITE, lying=False):
    s = P(60) * scale
    if lying:
        d.ellipse((x - s * .25, y - s * .25, x + s * .25, y + s * .25), fill=col)
        d.line((x + s * .25, y, x + s * 1.6, y), fill=col, width=int(s * .22))
        d.line((x + s * 1.6, y, x + s * 2.3, y - s * .15), fill=col, width=int(s * .16))
        d.line((x + s * 1.6, y, x + s * 2.3, y + s * .2), fill=col, width=int(s * .16)); return
    d.ellipse((x - s * .3, y - s * 2.2, x + s * .3, y - s * 1.6), fill=col)
    d.line((x, y - s * 1.6, x, y - s * .5), fill=col, width=int(s * .22))
    d.line((x, y - s * .5, x - s * .4, y + s * .4), fill=col, width=int(s * .18))
    d.line((x, y - s * .5, x + s * .4, y + s * .4), fill=col, width=int(s * .18))
    d.line((x, y - s * 1.4, x - s * .5, y - s * .7), fill=col, width=int(s * .16))
    d.line((x, y - s * 1.4, x + s * .5, y - s * .7), fill=col, width=int(s * .16))

def r_weight(img, d, t, dur):
    d.line((0, H * 0.75, W, H * 0.75), fill=(90, 90, 110), width=P(4))
    sink = P(25) * ease(t / 0.5)
    figure(d, W * 0.4, H * 0.75 + sink * 0.2, 1.8 - 0.2 * ease(t / 0.5))
    a_, b_ = EX.get("w", ("70 kg", "→ 140 kg"))
    text_c(d, (W * 0.62, H * 0.45), a_, 80, fill=(170, 170, 170))
    if t > 0.3: text_c(d, (W * 0.62, H * 0.58), b_, 110, fill=RED)

def r_plane(img, d, t, dur):
    y = H * 0.66; d.rectangle((0, y, W, y + P(70)), fill=(50, 50, 60))
    for x in range(0, W, P(160)): d.rectangle((x + P(20), y + P(30), x + P(100), y + P(40)), fill=(220, 220, 220))
    end = W * 0.88; d.rectangle((end, y - P(10), end + P(12), y + P(80)), fill=RED)
    x = W * 0.08 + (end - W * 0.2) * ease(t)
    d.polygon([(x, y - P(30)), (x + P(260), y - P(40)), (x + P(300), y - P(25)), (x + P(260), y - P(10)), (x, y - P(10))], fill=WHITE)
    d.polygon([(x + P(120), y - P(25)), (x + P(60), y - P(5)), (x + P(150), y - P(25))], fill=(180, 180, 190))
    d.polygon([(x, y - P(30)), (x - P(10), y - P(80)), (x + P(30), y - P(30))], fill=WHITE)
    text_c(d, (W * 0.5, H * 0.3), "NEEDS 2× LIFT", 72)

def r_moon_far(img, d, t, dur):
    paste_c(img, ASSETS["earth"], W * 0.35, H * 0.55)
    mx, my = W * 0.82, H * 0.32; paste_c(img, ASSETS["moon"], mx, my)
    d.line((W * 0.35, H * 0.55, mx, my), fill=(255, 255, 255, 60), width=P(2))
    text_c(d, ((W * 0.35 + mx) / 2, (H * 0.55 + my) / 2 - P(40)), "374,000 km", 44, fill=(200, 200, 200))

def r_greyout(img, d, t, dur):
    d.line((0, H * 0.75, W, H * 0.75), fill=(90, 90, 110), width=P(4))
    figure(d, W * 0.5, H * 0.75, 2.0)
    k = 0.88 * ease(t / 0.8)
    mask = Image.new("L", (W, H), int(255 * k)); md = ImageDraw.Draw(mask)
    r = (1 - k) * W * 0.6
    md.ellipse((W / 2 - r, H / 2 - r * 0.7, W / 2 + r, H / 2 + r * 0.7), fill=0)
    mask = mask.filter(ImageFilter.GaussianBlur(P(80)))
    img.paste((0, 0, 0), (0, 0, W, H), mask)

def r_flat(img, d, t, dur):
    d.line((0, H * 0.7, W, H * 0.7), fill=(90, 90, 110), width=P(4))
    for i in range(7):
        figure(d, W * 0.08 + i * W * 0.125, H * 0.7 - P(14), 0.55, lying=True)
    text_c(d, (W / 2, H * 0.35), "STAND UP = FAINT", 80, fill=RED)

def r_diver(img, d, t, dur):
    for y in range(0, H, 4):
        k = y / H; d.line((0, y, W * 0.5, y), fill=(int(10 + 10 * (1 - k)), int(60 * (1 - k) + 15), int(120 * (1 - k) + 30)))
    dy = H * 0.15 + H * 0.55 * ease(t / 0.7)
    figure(d, W * 0.25, dy, 0.9, col=(255, 220, 120))
    for m in range(0, 31, 10):
        y = H * 0.15 + H * 0.55 * m / 30
        d.line((W * 0.42, y, W * 0.48, y), fill=WHITE, width=P(3)); d.text((W * 0.405, y), f"{m} m", font=F(34, True), fill=WHITE, anchor="rm")
    text_c(d, (W * 0.75, H * 0.42), "4 atm", 130, fill=YEL)
    text_c(d, (W * 0.75, H * 0.56), "AT SEA LEVEL", 50)

def r_gauge(img, d, t, dur):
    cx, cy, r = W * 0.5, H * 0.62, P(330)
    mx = EX.get("max", 2.0); target = EX.get("val", 1.7)
    d.arc((cx - r, cy - r, cx + r, cy + r), 180, 360, fill=(120, 120, 130), width=P(26))
    d.arc((cx - r, cy - r, cx + r, cy + r), 180 + 180 * 1.6 / mx, 360, fill=RED, width=P(26))
    for q in range(5):
        v = mx * q / 4; a = math.pi + math.pi * v / mx
        d.text((cx + (r + P(55)) * math.cos(a), cy + (r + P(55)) * math.sin(a)), f"{v:.1f}", font=F(34, True), fill=WHITE, anchor="mm")
    val = target * ease(t / 0.7); a = math.pi + math.pi * val / mx
    d.line((cx, cy, cx + r * 0.9 * math.cos(a), cy + r * 0.9 * math.sin(a)), fill=YEL, width=P(10))
    d.ellipse((cx - P(20), cy - P(20), cx + P(20), cy + P(20)), fill=YEL)
    text_c(d, (cx, cy + P(80)), f"OXYGEN: {val:.1f}", 64, fill=RED if val > 1.6 else WHITE)
    la = math.pi + math.pi * 1.6 / mx
    text_c(d, (cx + (r + P(190)) * math.cos(la), cy + (r + P(150)) * math.sin(la)), "LIMIT 1.6", 40, fill=RED)

def r_gps(img, d, t, dur):
    ex, ey = W * 0.4, H * 0.52; paste_c(img, ASSETS["earth_small"], ex, ey); R0 = P(400)
    k = ease(t / 0.6); rp = R0 * (1 - 0.67 * k); a = (R0 + rp) / 2; c = a - rp
    b = math.sqrt(max(1, R0 * rp))
    d.ellipse((ex - R0, ey - R0, ex + R0, ey + R0), outline=(90, 90, 110), width=P(3))
    d.ellipse((ex - a + c, ey - b, ex + a + c, ey + b), outline=YEL, width=P(5))
    d.text((ex + R0 + P(30), ey), "20,000 km", font=F(36), fill=(200, 200, 200), anchor="lm")
    d.text((ex - rp - P(20), ey + P(40)), "2,500 km", font=F(36), fill=YEL, anchor="rm")

def r_ribs(img, d, t, dur):
    cx, cy = W * 0.45, H * 0.5
    breathe = math.sin(t * dur * 1.2) * P(6)
    for i in range(7):
        y = cy - P(220) + i * P(65) + breathe
        d.arc((cx - P(260), y - P(60), cx - P(10), y + P(120)), 190, 300, fill=(220, 220, 230), width=P(16))
        d.arc((cx + P(10), y - P(60), cx + P(260), y + P(120)), 240, 350, fill=(220, 220, 230), width=P(16))
    d.line((cx, cy - P(260), cx, cy + P(250)), fill=(220, 220, 230), width=P(20))
    for i in range(5):
        x = cx - P(300) + i * P(150); y = cy - P(380) + P(30) * math.sin(t * 8 + i)
        d.line((x, y, x, y + P(90)), fill=RED, width=P(10)); d.polygon([(x - P(22), y + P(80)), (x + P(22), y + P(80)), (x, y + P(115))], fill=RED)
    text_c(d, (W * 0.78, H * 0.5), "×8", 220, fill=RED)

def r_speculative(img, d, t, dur):
    r_flat(img, d, t, dur)
    d.rounded_rectangle((W * 0.3, H * 0.12, W * 0.7, H * 0.22), P(16), fill=(255, 214, 0, 230))
    text_c(d, (W / 2, H * 0.17), "SPECULATIVE ESTIMATE", 50, fill=(0, 0, 0), stroke=0)

def moon_scene(d, img, t, dist_from, dist_to, roche=False):
    ex, ey = W * 0.3, H * 0.55; paste_c(img, ASSETS["earth"], ex, ey); R = ASSETS["earth"].width / 2
    k = ease(t / 0.7); frac = dist_from + (dist_to - dist_from) * k
    mx = ex + R + (W * 0.65 - R) * frac; my = ey - P(80) * frac
    if roche:
        rr = R * 2.3; d.ellipse((ex - rr, ey - rr, ex + rr, ey + rr), outline=(255, 60, 40, 200), width=P(4))
        d.text((ex + rr * 0.72, ey - rr * 0.8), "ROCHE LIMIT", font=F(36, True), fill=RED)
    paste_c(img, ASSETS["moon"], mx, my)
    return mx, my

def r_moon_approach(img, d, t, dur):
    mx, my = moon_scene(d, img, t, 1.0, 0.45)
    text_c(d, (mx, my - P(130)), "~95× TIDAL PULL", 44, fill=ORANGE)

def r_collapse(img, d, t, dur):
    base = H * 0.78; d.rectangle((0, base, W, H), fill=(30, 30, 35))
    random.seed(8)
    for i in range(9):
        x = W * 0.06 + i * W * 0.1; hgt = random.randint(P(180), P(450)); w = P(110)
        fall = ease((t - i * 0.06) / 0.5)
        hh = hgt * (1 - 0.85 * fall)
        d.rectangle((x, base - hh, x + w, base), fill=(70 + i * 5, 70 + i * 5, 85))
        for yy in range(int(base - hh) + P(15), int(base), P(35)):
            d.rectangle((x + P(15), yy, x + w - P(15), yy + P(12)), fill=(210, 190, 120))
        if fall > 0.1:
            for _ in range(5):
                px = x + random.randint(0, w); py = base - random.randint(0, int(P(60) * fall) + 1)
                d.ellipse((px - P(8), py - P(8), px + P(8), py + P(8)), fill=(150, 140, 130))

def r_moon_roche(img, d, t, dur):
    mx, my = moon_scene(d, img, t, 0.45, 0.06, roche=True)
    if t > 0.6:
        for i in range(6):
            a = i * 1.05; d.line((mx, my, mx + P(70) * math.cos(a), my + P(70) * math.sin(a)), fill=ORANGE, width=P(4))

def r_moon_break(img, d, t, dur):
    ex, ey = W * 0.3, H * 0.55; paste_c(img, ASSETS["earth"], ex, ey); R = ASSETS["earth"].width / 2
    mx, my = ex + R + (W * 0.65 - R) * 0.06, ey - P(5)
    k = ease(t / 0.8); random.seed(12)
    for i in range(90):
        ang = random.uniform(-math.pi, math.pi); sp = random.uniform(0.2, 1.0)
        orb = ang + k * sp * 2.2
        rr = (R * 1.25) + P(40) * random.uniform(-1, 1) * k
        fx = (1 - k) * (mx + random.uniform(-P(60), P(60))) + k * (ex + rr * math.cos(orb))
        fy = (1 - k) * (my + random.uniform(-P(60), P(60))) + k * (ey + rr * 0.35 * math.sin(orb))
        s = random.randint(P(4), P(16)) * (1 - 0.4 * k)
        d.ellipse((fx - s, fy - s, fx + s, fy + s), fill=(200, 190, 180) if random.random() > .3 else ORANGE)

def r_debris(img, d, t, dur):
    for y in range(0, H, 3):
        k = y / H; d.line((0, y, W, y), fill=(int(20 + 60 * k), int(10 + 15 * k), int(30 - 20 * k)))
    d.rectangle((0, H * 0.8, W, H), fill=(15, 10, 10))
    d.arc((-W * 0.2, H * 0.1, W * 1.2, H * 1.4), 190, 350, fill=(230, 220, 200, 120), width=P(20))
    random.seed(21)
    for i in range(18):
        start = random.uniform(0, 0.8); k = (t - start) / 0.25
        if k < 0 or k > 1.2: continue
        x0 = random.uniform(0, W); x = x0 + P(300) * k; y = H * 0.15 + (H * 0.65) * k
        d.line((x - P(120), y - P(180), x, y), fill=(255, 160, 60, 180), width=P(10))
        d.ellipse((x - P(14), y - P(14), x + P(14), y + P(14)), fill=(255, 240, 200))
        if k > 1:
            d.ellipse((x - P(90), H * 0.8 - P(60), x + P(90), H * 0.8 + P(20)), fill=(255, 120, 20, 200))

def r_energy(img, d, t, dur):
    k = ease(t / 0.7)
    d.text((P(120), H * 0.33), "BOIL ALL OCEANS", font=F(46), fill=WHITE)
    d.rectangle((P(120), H * 0.4, P(120) + P(60), H * 0.46), fill=BLUE)
    d.text((P(120), H * 0.56), "MOON IMPACT", font=F(46), fill=WHITE)
    d.rectangle((P(120), H * 0.63, P(120) + (W + P(200)) * k, H * 0.69), fill=RED)
    text_c(d, (W * 0.62, H * 0.42), "1×", 70, fill=BLUE)
    if k > 0.7: text_c(d, (W * 0.62, H * 0.53), "> 10,000×", 90, fill=RED)

def r_molten(img, d, t, dur):
    e = ASSETS["molten"]; paste_c(img, e, W * 0.5 + P(30) * math.sin(t * 2), H * 0.52)

def r_tower(img, d, t, dur):
    for y in range(0, H, 3):
        k = 1 - y / H; d.line((0, y, W, y), fill=(int(5 + 40 * (1 - k) ** 4), int(5 + 50 * (1 - k) ** 4), int(15 + 90 * (1 - k) ** 4)))
    base = H * 0.8; cx = W * 0.3
    d.polygon([(cx - P(70), base), (cx + P(70), base), (cx + P(20), H * 0.2), (cx, H * 0.08), (cx - P(20), H * 0.2)], fill=(170, 180, 200))
    d.rectangle((0, base, W, H), fill=(20, 20, 25))
    haze = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hd = ImageDraw.Draw(haze)
    hd.rectangle((0, base - P(240), W, base), fill=(180, 160, 140, 120)); haze = haze.filter(ImageFilter.GaussianBlur(P(40)))
    img.paste(haze, (0, 0), haze); d = ImageDraw.Draw(img, "RGBA")
    d.line((cx + P(20), H * 0.2, W * 0.42, H * 0.3), fill=WHITE, width=P(3))
    d.text((W * 0.43, H * 0.3), "TOP: thinner than Everest", font=F(42), fill=YEL, anchor="lm")
    d.line((cx + P(80), base - P(20), W * 0.42, H * 0.62), fill=WHITE, width=P(3))
    d.text((W * 0.43, H * 0.62), "STREET: 64 atm", font=F(42), fill=RED, anchor="lm")

def r_bacteria(img, d, t, dur):
    cx, cy, r = W * 0.42, H * 0.5, P(360)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(25, 40, 30), outline=(200, 200, 200), width=P(10))
    random.seed(30); n = int(20 + 60 * ease(t))
    for i in range(n):
        a = random.uniform(0, 2 * math.pi); rr = r * math.sqrt(random.uniform(0, 0.85))
        x, y = cx + rr * math.cos(a) + P(6) * math.sin(t * 9 + i), cy + rr * math.sin(a)
        ang = random.uniform(0, math.pi)
        d.line((x - P(22) * math.cos(ang), y - P(22) * math.sin(ang), x + P(22) * math.cos(ang), y + P(22) * math.sin(ang)), fill=(140, 230, 140), width=P(14))
    text_c(d, (W * 0.78, H * 0.42), "403,627 × g", 64, fill=(140, 230, 140))
    text_c(d, (W * 0.78, H * 0.52), "real experiment, 2011", 36)

def r_timeline(img, d, t, dur):
    y = H * 0.5; x0, x1 = P(140), W - P(140)
    d.line((x0, y, x1, y), fill=WHITE, width=P(6))
    marks = [("ISS", "5 min"), ("YOU", "~day 3"), ("MOON", "day 4"), ("PLANET", "day 6")]
    hl = EX.get("hl")
    for i, (a, b) in enumerate(marks):
        if hl is None and t < i * 0.18: continue
        if hl == i:
            d.rounded_rectangle((x0 + (x1 - x0) * i / 4 + P(20), y - P(150), x0 + (x1 - x0) * (i + 1) / 4 - P(20), y + P(150)), P(20), outline=RED, width=P(6))
            text_c(d, (x0 + (x1 - x0) * (i + 0.5) / 4, y + P(200)), "AIR", 80, fill=RED)
        x = x0 + (x1 - x0) * (i + 0.5) / len(marks)
        d.ellipse((x - P(18), y - P(18), x + P(18), y + P(18)), fill=RED)
        text_c(d, (x, y - P(80)), a, 60, fill=YEL); text_c(d, (x, y + P(80)), b, 52)

def r_question(img, d, t, dur):
    text_c(d, (W / 2, H * 0.38), "WHICH GETS YOU FIRST?", 90, fill=YEL)
    text_c(d, (W * 0.3, H * 0.58), "DAY 3: OXYGEN", 64)
    text_c(d, (W * 0.7, H * 0.58), "DAY 4+: THE MOON", 64)
    text_c(d, (W / 2, H * 0.75), "tell me in the comments", 44, fill=(200, 200, 200))

def r_venus(img, d, t, dur):
    r = P(300); cx, cy = W * 0.5, H * 0.48
    v = Image.new("RGBA", (2 * r, 2 * r)); vd = ImageDraw.Draw(v)
    for i in range(r, 0, -4): vd.ellipse((r - i, r - i, r + i, r + i), fill=(255, int(150 + 60 * (1 - i / r)), int(40 + 60 * (1 - i / r)), 255))
    img.paste(v, (int(cx - r), int(cy - r)), v)
    text_c(d, (cx, cy), "30 DAYS", 120, fill=WHITE)

def r_end(img, d, t, dur):
    d.rounded_rectangle((P(160), P(260), P(160) + P(960), P(260) + P(540)), P(20), outline=WHITE, width=P(6))
    text_c(d, (P(640), P(530)), "NEXT VIDEO", 60)
    d.ellipse((P(1380), P(380), P(1380) + P(300), P(380) + P(300)), outline=WHITE, width=P(6))
    text_c(d, (P(1530), P(530)), "SUBSCRIBE", 44)

EX = {}
def r_rules(img, d, t, dur):
    r_earth_calm(img, d, t, dur)
    for i, line in enumerate(["1. Only Earth gets heavier", "2. Sun and Moon unchanged", "3. Earth stays the same size"]):
        if t > 0.12 + i * 0.22:
            d.rounded_rectangle((P(60), H * (0.2 + i * 0.11) - P(40), P(820), H * (0.2 + i * 0.11) + P(40)), P(14), fill=(0, 0, 0, 190))
            d.text((P(90), H * (0.2 + i * 0.11)), line, font=F(48), fill=WHITE, anchor="lm")

def r_crew(img, d, t, dur):
    d.rounded_rectangle((W * 0.15, H * 0.18, W * 0.75, H * 0.78), P(60), fill=(40, 45, 60), outline=(150, 160, 180), width=P(8))
    d.ellipse((W * 0.62, H * 0.3, W * 0.72, H * 0.48), fill=(10, 20, 50), outline=(150, 160, 180), width=P(6))
    fy = H * 0.5 + P(20) * math.sin(t * dur * 1.5)
    figure(d, W * 0.42, fy + P(80), 1.3)
    on = int(t * dur * 2) % 2 == 0
    d.ellipse((W * 0.2, H * 0.22, W * 0.2 + P(50), H * 0.22 + P(50)), fill=RED if on else (90, 20, 20))
    text_c(d, (W * 0.45, H * 0.28), "WEIGHTLESS", 54, fill=(140, 200, 255))

def r_drop(img, d, t, dur):
    g = EX.get("g", 2); top, floor = H * 0.18, H * 0.74
    d.line((0, floor, W, floor), fill=(90, 90, 110), width=P(4))
    T = 0.75
    for j, (gg, x, lab) in enumerate([(1, W * 0.3, "1x"), (g, W * 0.6, f"{g}x")]):
        tt = (t % 1.0) / T; k = min(1, tt * tt * gg)
        y = top + (floor - top - P(60)) * k
        d.rounded_rectangle((x - P(30), y, x + P(30), y + P(60)), P(8), fill=WHITE if j == 0 else RED)
        text_c(d, (x, top - P(50)), lab, 60, fill=WHITE if j == 0 else RED)
    text_c(d, (W * 0.45, H * 0.08 + P(60)), "1/√%d of the time · %d× the impact energy" % (g, g), 44, fill=(220, 220, 220))

def r_atmos(img, d, t, dur):
    x0, y0, x1, y1 = W * 0.12, H * 0.16, W * 0.72, H * 0.8
    d.line((x0, y1, x1, y1), fill=WHITE, width=P(3)); d.line((x0, y0, x0, y1), fill=WHITE, width=P(3))
    d.text((x0, y0 - P(40)), "altitude (km)", font=F(34, True), fill=WHITE, anchor="lm"); d.text((x1, y1 - P(30)), "pressure →", font=F(34, True), fill=WHITE, anchor="rm")
    for km in range(0, 11, 2): d.text((x0 - P(20), y1 - (y1 - y0) * km / 10), str(km), font=F(30, True), fill=WHITE, anchor="rm")
    k = ease(t / 0.6)
    for g, col in [(1, BLUE), (8, RED)]:
        pts = []
        for i in range(0, 101):
            h = 10 * i / 100; pr = g * math.exp(-h / (8.4 / g))
            pts.append((x0 + (x1 - x0) * min(pr, 8) / 8 * k + 0, y1 - (y1 - y0) * h / 10))
        d.line(pts, fill=col, width=P(6))
    ye = y1 - (y1 - y0) * 3.35 / 10
    d.line((x0, ye, x1, ye), fill=YEL, width=P(3))
    d.text((x1 + P(20), ye), "thinner than Everest's summit", font=F(36), fill=YEL, anchor="lm")
    d.text((x1 + P(20), y1 - P(60)), "8x gravity", font=F(40), fill=RED, anchor="lm"); d.text((x1 + P(20), y1 - P(120)), "today", font=F(40), fill=BLUE, anchor="lm")

def r_moon_orbits(img, d, t, dur):
    ex, ey = W * 0.42, H * 0.52; paste_c(img, ASSETS["earth_small"], ex, ey); R0 = P(380)
    for i, (ecc, col, lab) in enumerate([(0.03, (120, 200, 255), "day 1"), (0.18, YEL, "day 2"), (0.78, RED, "day 3")]):
        if t < i * 0.25: continue
        a = R0 * (1 - ecc / 2); c = a * ecc; b = a * math.sqrt(1 - ecc * ecc)
        d.ellipse((ex - c - a, ey - b, ex - c + a, ey + b), outline=col, width=P(5))
        d.text((P(120), H * 0.25 + i * P(60)), lab, font=F(44), fill=col, anchor="lm")

def r_tidal_arrows(img, d, t, dur):
    cx, cy = W * 0.5, H * 0.5; st = 1 + 0.25 * ease(t / 0.8)
    rx, ry = P(220) * st, P(220) / st
    d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(190, 190, 185))
    paste_c(img, ASSETS["earth_small"], W * 0.1, cy)
    d.line((cx - rx - P(20), cy, cx - rx - P(320), cy), fill=RED, width=P(16)); d.polygon([(cx - rx - P(320), cy - P(30)), (cx - rx - P(320), cy + P(30)), (cx - rx - P(380), cy)], fill=RED)
    d.line((cx + rx + P(20), cy, cx + rx + P(120), cy), fill=ORANGE, width=P(10))
    text_c(d, (cx - rx - P(200), cy - P(70)), "NEAR SIDE", 40, fill=RED); text_c(d, (cx + rx + P(90), cy - P(60)), "FAR SIDE", 40, fill=ORANGE)

def r_speedbars(img, d, t, dur):
    k = ease(t / 0.6)
    for i, (lab, v, col) in enumerate([("dinosaur asteroid ~20 km/s", 20, (200, 200, 200)), ("Moon fragments 60+ km/s", 63, RED)]):
        y = H * (0.35 + i * 0.2)
        d.text((P(120), y - P(50)), lab, font=F(48), fill=WHITE)
        d.rectangle((P(120), y, P(120) + (W * 0.75) * v / 63 * k, y + P(60)), fill=col)

def r_theia(img, d, t, dur):
    ex, ey = W * 0.55, H * 0.52; e = ASSETS["molten"]; paste_c(img, e, ex, ey)
    k = ease(t / 0.5); tx = W * 0.05 + (ex - P(250) - W * 0.05) * k
    d.ellipse((tx - P(130), ey - P(250) - P(130), tx + P(130), ey - P(250) + P(130)), fill=(170, 110, 80))
    if k >= 1: d.ellipse((ex - P(380), ey - P(420), ex - P(120), ey - P(160)), fill=(255, 230, 150, 200))
    text_c(d, (W * 0.25, H * 0.15), "4.5 billion years ago", 50, fill=(220, 220, 220))

R = {k[2:]: v for k, v in globals().items() if k.startswith("r_")}

def render_scene(args):
    idx, kind, head, day, extra, dur, path, first = args
    assets()
    n = int(round(dur * FPS))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", path]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        t = f / max(1, n - 1)
        img = STAR.copy(); d = ImageDraw.Draw(img, "RGBA")
        global EX; EX = extra
        R[kind](img, d, t, dur)
        if kind != "end":
            chapter_tag(img, day); counter(img, day, extra, t * dur, first); headline(img, head, t, dur)
        fade = min(1, f / 6, (n - 1 - f) / 6)
        if fade < 1: img = Image.blend(Image.new("RGB", (W, H)), img, max(0, fade))
        p.stdin.write(img.tobytes())
    p.stdin.close(); p.wait()
    return path

def wav_dur(p):
    with wave.open(p) as w: return w.getnframes() / w.getframerate()

def main():
    paras = narration()
    assert len(paras) == len(SCENES), (len(paras), len(SCENES))
    scenes = SCENES[:3] if PREVIEW else SCENES
    jobs, srt, t0, chapters = [], [], 0.0, []
    prev_day = None
    for i, ((kind, head, day, extra), text) in enumerate(zip(scenes, paras)):
        wav = os.path.join(TMP, f"a{i:02d}.wav")
        if not os.path.exists(wav):
            subprocess.run([sys.executable, "-m", "piper", "-m", VOICE, "-f", wav, "--sentence-silence", "0.35", "--length-scale", os.environ.get("LS", "1.06")],
                           input=text.encode(), check=True, capture_output=True)
        dur = wav_dur(wav) + 1.2
        jobs.append((i, kind, head, day, extra, dur, os.path.join(TMP, f"v{i:02d}.mp4"), day != prev_day))
        if 'ch' in extra: chapters.append((t0, extra['ch']))
        srt.append((t0 + 0.2, t0 + dur - 0.4, text)); t0 += dur; prev_day = day
    if not PREVIEW:
        jobs.append((len(jobs), "end", "", 7, {}, 20.0, os.path.join(TMP, "vend.mp4"), False))
    with Pool(4) as pool:
        for pth in pool.imap_unordered(render_scene, jobs): print("rendered", os.path.basename(pth), flush=True)
    # audio track: scene wavs padded to scene durations + 20 s silence for end screen
    lst = os.path.join(TMP, "audio.txt")
    with open(lst, "w") as fh:
        for j in jobs:
            i = j[0]; dur = j[5]
            pad = os.path.join(TMP, f"p{i:02d}.wav")
            src = os.path.join(TMP, f"a{i:02d}.wav")
            if j[1] == "end":
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", str(dur), pad], check=True)
            else:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", f"adelay=200,apad", "-t", f"{dur:.3f}", "-ar", "22050", "-ac", "1", pad], check=True)
            fh.write(f"file '{pad}'\n")
    vl = os.path.join(TMP, "video.txt")
    with open(vl, "w") as fh:
        for j in jobs: fh.write(f"file '{j[6]}'\n")
    name = "video-01-preview.mp4" if PREVIEW else "video-01-gravity-doubles.mp4"
    out = os.path.join(OUT, name)
    total = sum(j[5] for j in jobs)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", vl,
                    "-f", "concat", "-safe", "0", "-i", lst,
                    "-f", "lavfi", "-t", f"{total:.2f}", "-i", "anoisesrc=c=brown:a=0.02:r=44100",
                    "-filter_complex", "[2:a]lowpass=f=180,volume=0.5[hum];[1:a]aresample=44100,loudnorm=I=-16:TP=-2:LRA=11[v];[v][hum]amix=inputs=2:duration=first:normalize=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    def ts(x):
        h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int((s % 1) * 1000):03d}"
    with open(out.replace(".mp4", ".srt"), "w") as fh:
        for k, (a, b, txt) in enumerate(srt, 1): fh.write(f"{k}\n{ts(a)} --> {ts(b)}\n{txt}\n\n")
    with open(out.replace(".mp4", "-chapters.txt"), "w") as fh:
        for a, c in chapters: fh.write(f"{int(a // 60)}:{int(a % 60):02d} {c}\n")
    print("DONE", out, f"{total:.1f}s")

if __name__ == "__main__":
    main()
