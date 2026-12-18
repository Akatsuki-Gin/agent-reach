"""Cinematic shots for Video 2 (30 Days on Venus). Each shot returns (canvas_float, hud_fn)."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
import cz_engine as E
from cz_engine import P, ease, lerp, YEL, WHITE, RED, ORANGE, CYAN
from v1_shots import layer, add_layer, over_layer, planet, rain, molten as v1_molten

GREEN = (90, 230, 120)
LEG = None
_C = {}

# ---------------------------------------------------------------- textures / planes
def ptex(key, beta, seed, n=512):
    if key not in _C:
        a = E.fbm(n, n, beta, seed).astype(np.float32); lo, hi = np.percentile(a, (2, 98))
        _C[key] = np.clip((a - lo) / (hi - lo), 0, 1)
    return _C[key]

def grid(hy, down=2):
    k = ("grid", hy, down, E.W)
    if k not in _C:
        old = [q for q in _C if isinstance(q, tuple) and q[0] == "grid"]
        if len(old) > 6: del _C[old[0]]
        h = (E.H - hy) // down + 1; w = E.W // down + 1
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        z = 1.0 / ((yy + 0.6) * down / E.H)            # depth: large near horizon
        _C[k] = (xx * down - E.W / 2) / E.H, z
    return _C[k]

def ground_plane(c, T, hy, key, beta, seed, stops, speed=0.08, side=0.0, fog=(255, 180, 90), fogk=0.06, scale=0.35, shimmer=0.0):
    """Perspective textured plane below horizon hy (pixels). Writes into canvas."""
    hy = int(min(max(hy, E.H * 0.02), E.H * 0.97)); down = 2
    gx, z = grid(hy, down); tx = ptex(key, beta, seed); n = tx.shape[0]
    u = (gx * z * scale * n + side * T * n) ; v = (z * scale * n * 0.5 + T * speed * n)
    if shimmer:
        u = u + np.sin(z * 3 + T * 6) * shimmer * n * 0.004 * np.minimum(z, 8)
    val = tx[(v.astype(np.int64)) % n, (u.astype(np.int64)) % n]
    col = E.ramp(val, stops)
    f = np.exp(-1.0 / (z * fogk + 1e-3) * 0.6)[..., None]
    col = col * (1 - f) + np.array(fog, np.float32)[None, None] / 255 * f
    col = col * np.clip(0.55 + 0.45 / np.maximum(z, 1) ** 0.3, 0, 1)[..., None]
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).resize((E.W, (E.H - hy) // down * down + down), Image.BILINEAR)
    a = np.asarray(im).astype(np.float32)[:E.H - hy] / 255
    c[hy:hy + a.shape[0]] = a[:c.shape[0] - hy]
    return c

SURF = [(0, (55, 32, 18)), (0.45, (120, 70, 35)), (0.7, (170, 105, 55)), (1, (215, 150, 85))]
CLOUD = [(0, (175, 140, 85)), (0.5, (230, 205, 150)), (1, (255, 248, 225))]

def surface(t, dur, hy=0.46, dim=1.0, speed=0.05, shimmer=1.0, sky=((150, 70, 25), (255, 170, 70))):
    T = t * dur; HY = E.H * hy
    c = E.sky_gradient(sky[0], sky[1], ((255, 190, 100), hy, 0.06))
    ground_plane(c, T, HY, "rock", 2.3, 61, SURF, speed=speed, fog=(240, 150, 70), fogk=0.05, shimmer=shimmer)
    return c * dim

def cloud_deck(t, dur, hy=0.55, speed=0.12, side=0.03, sky=((25, 35, 80), (255, 225, 170)), dim=1.0, sun=None):
    T = t * dur; HY = E.H * hy
    c = E.sky_gradient(sky[0], sky[1], ((255, 230, 180), hy, 0.05))
    c += E.space_bg(T, "blue", neb=0.0) * np.clip(np.linspace(1.2, -0.6, E.H, dtype=np.float32), 0, 1)[:, None, None] * 0.6
    if sun is not None:
        sx, sy, r = sun
        yy, xx = np.mgrid[0:E.H:4, 0:E.W:4].astype(np.float32)
        g = np.exp(-(((xx - sx) ** 2 + (yy - sy) ** 2) / (r * r)))
        g = np.asarray(Image.fromarray((np.clip(g, 0, 1) * 255).astype(np.uint8)).resize((E.W, E.H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
        c += g * np.array([1.4, 1.1, 0.7], np.float32)
    ground_plane(c, T, HY, "cloud", 2.8, 71, CLOUD, speed=speed, side=side, fog=(255, 235, 200), fogk=0.08, scale=0.22)
    return c * dim

def habitat(d, cx, cy, s=1.0, leak=0.0, lit=1.0, panels=False):
    """Balloon habitat silhouette (RGBA layer)."""
    s = E.S * s; ew, eh = 320 * s, 150 * s
    d.ellipse((cx - ew, cy - eh, cx + ew, cy + eh), fill=(205, 200, 188, 255))
    d.ellipse((cx - ew * 0.92, cy - eh * 0.95, cx + ew * 0.7, cy + eh * 0.25), fill=(238, 234, 222, 255))
    d.ellipse((cx - ew * 0.75, cy - eh * 0.85, cx + ew * 0.2, cy - eh * 0.35), fill=(252, 250, 244, 255))
    for k in (-0.5, 0, 0.5):
        d.arc((cx - ew * (1 - abs(k) * 0.4), cy - eh, cx + ew * (1 - abs(k) * 0.4), cy + eh), 270 - 80, 270 + 80, fill=(170, 165, 150, 255), width=max(1, int(2 * s)))
    if panels:
        for i in range(-3, 4):
            x = cx + i * 70 * s; y = cy - eh * math.sqrt(max(0, 1 - (i * 70 * s / ew) ** 2)) - 6 * s
            d.polygon([(x - 30 * s, y), (x + 30 * s, y), (x + 26 * s, y - 14 * s), (x - 26 * s, y - 14 * s)], fill=(40, 60, 120, 255), outline=(150, 180, 240, 255))
    gy = cy + eh + 90 * s
    for k in (-1, 1): d.line((cx + k * ew * 0.5, cy + eh * 0.8, cx + k * 50 * s, gy - 30 * s), fill=(90, 90, 95, 255), width=max(1, int(3 * s)))
    d.rounded_rectangle((cx - 70 * s, gy - 30 * s, cx + 70 * s, gy + 40 * s), int(12 * s), fill=(150, 150, 160, 255))
    for i in range(3):
        d.rectangle((cx - 55 * s + i * 40 * s, gy - 12 * s, cx - 30 * s + i * 40 * s, gy + 10 * s), fill=(255, 210, 120, int(255 * lit)))
    if leak > 0:
        x0, y0 = cx + ew * 0.55, cy - eh * 0.4
        d.line((x0, y0, x0 + 30 * s, y0 + 40 * s, x0 + 10 * s, y0 + 70 * s), fill=(40, 20, 10, 255), width=max(1, int(5 * s)))

def venus_globe(t, dur, R=380, cx=None, cy=None, push=0.06, light=(-0.6, 0.25, 0.75), pal="gold", spin=0.01):
    T = t * dur; c = E.space_bg(T, pal)
    v = planet("venus%d" % R, "venus", P(R), atmo=(1.0, 0.8, 0.45), atmo_k=0.9)
    sc = 1 + push * ease(t)
    E.blit(c, v.render(rot=T * spin, light=light), cx or E.W * 0.55, cy or E.H * 0.52, sc)
    return c, P(R) * sc

def hudtext(lines):
    """lines: list of (x, y, text, size, color, start_t)."""
    def mk(t):
        def hud(img):
            d = ImageDraw.Draw(img, "RGBA")
            for x, y, s, size, col, st in lines:
                if y < E.H * 0.32: x = min(x, E.W * 0.4); y = max(y, E.H * 0.125)
                if y > E.H * 0.8: y = E.H * 0.74
                k = ease((t - st) / 0.12)
                if k > 0: E.text(d, (x, y + P(20) * (1 - k)), s, size, col[:3] + (int(255 * k),), stroke=3)
        return hud
    return mk

def stamp(d, s, t, x=None, y=None, col=(255, 214, 0)):
    k = ease((t - 0.15) / 0.15)
    if k <= 0: return
    x = x or E.W * 0.4; y = y or E.H * 0.16; w = d.textlength(s, font=E.F(46)) / 2 + P(30)
    d.rounded_rectangle((x - w, y - P(36), x + w, y + P(36)), P(12), fill=col + (int(230 * k),))
    E.text(d, (x, y), s, 46, (0, 0, 0, int(255 * k)))

# ---------------------------------------------------------------- shots
def s_open(t, dur, ex):
    c = surface(t, dur, speed=0.03)
    g, dg = layer(); r = P(300)
    dg.ellipse((E.W * 0.62 - r, E.H * 0.6 - r, E.W * 0.62 + r, E.H * 0.6 + r * 0.8), fill=(255, 90, 30, int(25 + 25 * ease(t))))
    c = add_layer(c, g, glow=True, gain=0.6)
    im, d = layer(True); E.lander(d, E.W * 0.62, E.H * 0.8, 1.6, heat=0.5 + 0.5 * ease(t))
    return over_layer(c, im), None

def s_globe(t, dur, ex):
    c, _ = venus_globe(t, dur, R=ex.get("R", 380), push=0.1); return c, None

def s_rehook(t, dur, ex):
    tilt = ease((t - 0.45) / 0.55)
    c = cloud_deck(t, dur, hy=lerp(0.6, 0.03, tilt), dim=lerp(1, 0.55, tilt))
    if tilt > 0: c = c * (1 - tilt * 0.5) + np.array([0.35, 0.12, 0.03], np.float32) * tilt
    im, d = layer(True); habitat(d, E.W * 0.5, E.H * (0.32 - 0.6 * tilt), 0.9); c = over_layer(c, im)
    return c, None

def s_rules(t, dur, ex):
    c, _ = venus_globe(t, dur, R=330, cx=E.W * 0.74, push=0.04)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        for i, line in enumerate(["TODAY'S BEST GEAR", "SURFACE OR CLOUDS ONLY", "SURVIVE 30 EARTH DAYS"]):
            k = ease((t - 0.08 - i * 0.22) / 0.12)
            if k <= 0: continue
            y = E.H * (0.3 + i * 0.12); x = P(110) - P(40) * (1 - k)
            d.rectangle((x - P(20), y - P(34), x - P(12), y + P(34)), fill=YEL + (int(255 * k),))
            d.text((x + P(10), y), line, font=E.F(46), fill=(255, 255, 255, int(255 * k)), anchor="lm")
    return c, hud

def s_mercury(t, dur, ex):
    T = t * dur; c = E.space_bg(T, "gold")
    m = planet("mercury", "moon", P(190), atmo=(0, 0, 0), atmo_k=0, halo=0.02)
    v = planet("venus_split", "venus", P(300), atmo=(1.0, 0.8, 0.45), atmo_k=0.9)
    E.blit(c, m.render(rot=T * 0.01, light=(0.6, 0.2, 0.8)), E.W * 0.27, E.H * 0.5, 1 + 0.05 * ease(t))
    E.blit(c, v.render(rot=T * 0.006, light=(-0.5, 0.2, 0.8)), E.W * 0.62, E.H * 0.46, 1 + 0.05 * ease(t))
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        E.text(d, (E.W * 0.27, E.H * 0.2), "MERCURY", 44, (220, 220, 220), stroke=2)
        E.text(d, (E.W * 0.27, E.H * 0.78), "~430°C max", 52, ORANGE, stroke=3)
        E.text(d, (E.W * 0.72, E.H * 0.77), "VENUS", 44, (255, 230, 180), stroke=2)
        k = ease((t - 0.35) / 0.15)
        if k > 0: E.text(d, (E.W * 0.72, E.H * 0.84), "464°C average", 64, RED[:3] + (int(255 * k),), stroke=3)
    return c, hud

def s_lead(t, dur, ex):
    c = surface(t, dur, hy=0.4, speed=0.02)
    im, d = layer(True); k = ease((t - 0.2) / 0.6); cx, base = E.W * 0.5, E.H * 0.78
    w = P(220) * (1 + 0.9 * k); h = P(110) * (1 - 0.85 * k)
    d.ellipse((cx - w, base - P(20), cx + w, base + P(30) * (0.5 + k)), fill=(150, 150, 160, int(255 * k)))
    d.polygon([(cx - P(200), base), (cx + P(200), base), (cx + P(160), base - h), (cx - P(160), base - h)], fill=(140, 142, 155, 255))
    d.polygon([(cx - P(160), base - h), (cx + P(160), base - h), (cx + P(120), base - h - P(30) * (1 - k)), (cx - P(120), base - h - P(30) * (1 - k))], fill=(185, 188, 200, 255))
    c = over_layer(c, im)
    return c, hudtext([(E.W * 0.5, E.H * 0.2, "LEAD MELTS AT 327°C", 58, WHITE, 0.05), (E.W * 0.5, E.H * 0.29, "VENUS: 464°C", 52, RED, 0.3)])(t)

def s_plains(t, dur, ex):
    T = t * dur; c = surface(t, dur, hy=0.5, speed=0.06)
    im, d = layer(True); cx = E.W * 0.7 - P(30) * t
    d.polygon([(cx - P(420), E.H * 0.5 + 2), (cx - P(60), E.H * 0.36), (cx + P(60), E.H * 0.36), (cx + P(420), E.H * 0.5 + 2)], fill=(95, 55, 30, 255))
    c = over_layer(c, im)
    g, dg = layer(); dg.ellipse((cx - P(50), E.H * 0.34, cx + P(50), E.H * 0.38), fill=(255, 120, 40, 200))
    for i in range(6):
        y = E.H * 0.34 - P(40) * i - (T * P(20)) % P(40); r = P(40) + P(18) * i
        dg.ellipse((cx - r, y - r * 0.5, cx + r, y + r * 0.5), fill=(120, 80, 60, 40))
    return add_layer(c, g), None

def s_sub(t, dur, ex):
    T = t * dur; c = E.sky_gradient((8, 40, 70), (0, 4, 10))
    im, d = layer(); rng = random.Random(4)
    for i in range(60):
        x = rng.uniform(0, E.W); y = (rng.uniform(0, E.H) - T * P(90) * rng.uniform(0.5, 1.4)) % E.H
        r = rng.uniform(P(1), P(4)); d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 200, 230, 120))
    c = add_layer(c, im, glow=False)
    im2, d2 = layer(True); k = ease(t / 0.9); cx, cy = E.W * 0.45, E.H * (0.3 + 0.25 * k)
    dent = P(40) * ease((t - 0.55) / 0.3)
    d2.rounded_rectangle((cx - P(300), cy - P(60), cx + P(300), cy + P(60)), P(60), fill=(60, 66, 74, 255))
    d2.rectangle((cx - P(60), cy - P(120), cx + P(40), cy - P(50)), fill=(55, 60, 68, 255))
    if dent: d2.ellipse((cx - P(80), cy - P(60) - dent * 0.2, cx + P(80), cy - P(60) + dent), fill=(8, 30, 52, 255))
    c = over_layer(c, im2)
    def hud(img):
        d3 = ImageDraw.Draw(img, "RGBA")
        for m in range(0, 901, 300):
            y = E.H * 0.18 + E.H * 0.6 * m / 900; d3.line((E.W * 0.84, y, E.W * 0.88, y), fill=(255, 255, 255, 220), width=P(3))
            d3.text((E.W * 0.89, y), f"{m} m", font=E.F(34, "m"), fill=WHITE, anchor="lm")
        yy = E.H * 0.18 + E.H * 0.6 * k; d3.polygon([(E.W * 0.83, yy), (E.W * 0.81, yy - P(14)), (E.W * 0.81, yy + P(14))], fill=YEL)
        E.text(d3, (E.W * 0.45, E.H * 0.74), "92 atm = 900 m UNDER THE SEA", 52, YEL, stroke=3)
    return c, hud

def s_thick(t, dur, ex):
    T = t * dur; c = surface(t, dur, hy=0.45, speed=0.02)
    im, d = layer()
    for i in range(14):
        y = E.H * (0.25 + i * 0.05)
        pts = [(x, y + P(14) * math.sin(x / P(120) + T * 1.5 + i)) for x in range(0, E.W + P(40), P(40))]
        d.line(pts, fill=(255, 200, 140, 50), width=P(3))
    c = add_layer(c, im, glow=False)
    im2, d2 = layer(True); x = E.W * (0.3 + 0.08 * t); y = E.H * 0.82
    d2.ellipse((x - P(28), y - P(250), x + P(28), y - P(195)), outline=(255, 255, 255, 220), width=P(4))
    d2.line((x, y - P(195), x, y - P(90)), fill=(255, 255, 255, 220), width=P(4))
    d2.line((x, y - P(90), x - P(40), y), fill=(255, 255, 255, 220), width=P(4)); d2.line((x, y - P(90), x + P(40), y), fill=(255, 255, 255, 220), width=P(4))
    d2.line((x, y - P(170), x + P(60), y - P(120)), fill=(255, 255, 255, 220), width=P(4)); d2.line((x, y - P(170), x - P(50), y - P(130)), fill=(255, 255, 255, 220), width=P(4))
    c = add_layer(c, im2, glow=False)
    return c, hudtext([(E.W * 0.62, E.H * 0.2, "~50× DENSER THAN OUR AIR", 56, WHITE, 0.1)])(t)

def s_dark(t, dur, ex):
    c = surface(t, dur, hy=0.5, dim=lerp(1.0, 0.45, ease(t / 0.7)), speed=0.02, sky=((90, 45, 20), (170, 100, 45)))
    return c, None

def s_speculative(t, dur, ex):
    c = surface(t, dur, hy=0.55, dim=0.55, speed=0.01)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); stamp(d, "SPECULATIVE: NO HUMAN EVER EXPOSED", t)
        x, y = E.W * 0.5, E.H * 0.78
        for seg in [((x, y - P(260)), (x, y - P(120))), ((x, y - P(120)), (x - P(50), y)), ((x, y - P(120)), (x + P(50), y)), ((x, y - P(220)), (x - P(70), y - P(150))), ((x, y - P(220)), (x + P(70), y - P(150)))]:
            d.line(seg, fill=(255, 255, 255, 200), width=P(5))
        d.ellipse((x - P(32), y - P(330), x + P(32), y - P(265)), outline=(255, 255, 255, 200), width=P(5))
    return c, hud

def s_oceans(t, dur, ex):
    T = t * dur; c = E.space_bg(T, "gold")
    k = ease((t - 0.2) / 0.6)
    e = planet("earth_old", "earth", P(340)); v = planet("venus_old", "venus", P(340), atmo=(1.0, 0.8, 0.45), atmo_k=0.9)
    a = e.render(rot=T * 0.006, cloud_rot=T * 0.008, light=(-0.5, 0.2, 0.8), night=0.0); b = v.render(rot=T * 0.006, light=(-0.5, 0.2, 0.8))
    E.blit(c, a * (1 - k) + b * k, E.W * 0.5, E.H * 0.5)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); stamp(d, "SPECULATIVE", t, y=E.H * 0.12)
    return c, hud

def descent_sky(t, dur, warm=0.6):
    T = t * dur; c = E.sky_gradient((60, 35, 30), (230, 140, 60), ((255, 170, 90), 0.6, 0.12))
    ground_plane(c, T, E.H * 0.62, "cloud", 2.8, 72, [(0, (120, 70, 35)), (1, (220, 150, 80))], speed=0.03, fog=(230, 140, 70), fogk=0.06)
    return c * warm

def parachute(d, cx, cy, s, col=(230, 220, 200)):
    s = E.S * s
    d.pieslice((cx - 120 * s, cy - 90 * s, cx + 120 * s, cy + 90 * s), 180, 360, fill=col + (255,))
    for k in (-1, -0.4, 0.4, 1): d.line((cx + k * 118 * s, cy, cx, cy + 170 * s), fill=(80, 80, 80, 255), width=max(1, int(2 * s)))

def s_venera7(t, dur, ex):
    T = t * dur; c = descent_sky(t, dur, 0.8)
    im, d = layer(True); cx = E.W * 0.5 + P(40) * math.sin(T * 0.6); cy = E.H * (0.2 + 0.25 * ease(t))
    parachute(d, cx, cy, 1.0); E.lander(d, cx, cy + P(280), 0.45)
    c = over_layer(c, im)
    return c, hudtext([(E.W * 0.22, E.H * 0.12, "VENERA 7 · 1970", 52, WHITE, 0.05), (E.W * 0.22, E.H * 0.2, "first data from another planet's surface", 32, YEL, 0.3)])(t)

def s_venera13(t, dur, ex):
    c = surface(t, dur, hy=0.42, speed=0.015)
    im, d = layer(True); E.lander(d, E.W * 0.5, E.H * 0.84, 1.8, heat=0.3 + 0.4 * ease(t)); c = over_layer(c, im)
    k = ease((t - 0.25) / 0.5)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA")
        if k > 0:
            w = int(E.W * 0.58 * k); x0 = int(E.W * 0.08); y0 = int(E.H * 0.12); h = P(120)
            strip = Image.fromarray((np.clip(surface(0.5, 10, hy=0.2, speed=0.0, shimmer=0)[int(E.H * 0.3):int(E.H * 0.3) + h, :w], 0, 1) * 255 * 0.9).astype(np.uint8))
            strip = strip.convert("L").convert("RGB"); img.paste(strip, (x0, y0))
            d2.rectangle((x0, y0, x0 + w, y0 + h), outline=(255, 255, 255, 180), width=P(2))
        E.text(d2, (E.W * 0.5, E.H * 0.3), "VENERA 13 · 1 MARCH 1982 · 127 MINUTES", 46, WHITE, stroke=3)
    return c, hud

def s_cutaway(t, dur, ex):
    c = surface(t, dur, hy=0.4, dim=0.6, speed=0.01)
    k = ease(t / 0.9)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); cx, cy, r = E.W * 0.5, E.H * 0.52, P(230)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(int(40 + 180 * k), int(110 - 40 * k), int(220 - 180 * k), 230), outline=(220, 220, 230, 255), width=P(14))
        for i in range(12):
            a = i / 12 * 2 * math.pi; r0 = r * 1.9; r1 = r * lerp(1.7, 1.05, ((t * 2.2 + i * 0.13) % 1))
            d.line((cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a)), fill=(255, 70, 40, 220), width=P(8))
        E.text(d, (cx, cy), "%d°C" % int(lerp(-10, 120, k)), 80, WHITE, stroke=4)
        E.text(d, (cx, cy + r + P(80)), "PRE-COOLED → COOKED", 46, YEL, stroke=3)
    return c, hud

def s_cooling(t, dur, ex):
    c = surface(t, dur, hy=0.45, dim=0.5, speed=0.01)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); k = ease(t / 0.5)
        d.rounded_rectangle((E.W * 0.36, E.H * 0.3, E.W * 0.52, E.H * 0.72), P(20), fill=(40, 120, 220, 200), outline=WHITE, width=P(4))
        E.text(d, (E.W * 0.44, E.H * 0.51), "30°C", 64, WHITE, stroke=3); E.text(d, (E.W * 0.44, E.H * 0.26), "INSIDE", 38, WHITE, stroke=2)
        E.text(d, (E.W * 0.78, E.H * 0.51), "464°C", 72, RED, stroke=3); E.text(d, (E.W * 0.78, E.H * 0.26), "OUTSIDE", 38, WHITE, stroke=2)
        x1 = E.W * 0.53 + (E.W * 0.16) * k; th = P(30) + P(10) * math.sin(t * dur * 4)
        d.rectangle((E.W * 0.53, E.H * 0.51 - th / 2, x1, E.H * 0.51 + th / 2), fill=RED + (230,))
        d.polygon([(x1, E.H * 0.51 - th * 1.4), (x1, E.H * 0.51 + th * 1.4), (x1 + P(50), E.H * 0.51)], fill=RED + (230,))
        E.text(d, (E.W * 0.61, E.H * 0.63), "HUGE POWER", 44, YEL, stroke=2)
    return c, hud

def s_chamber(t, dur, ex):
    T = t * dur; c = E.sky_gradient((10, 10, 14), (25, 22, 20))
    im, d = layer(True); cx, cy = E.W * 0.5, E.H * 0.55; push = 1 + 0.12 * ease(t); w, h = P(520) * push, P(260) * push
    d.rounded_rectangle((cx - w, cy - h, cx + w, cy + h), int(h), fill=(95, 98, 105, 255))
    for i in range(-4, 5): d.line((cx + i * w / 5, cy - h, cx + i * w / 5, cy + h), fill=(70, 72, 78, 255), width=P(6))
    d.ellipse((cx - P(80) * push, cy - P(80) * push, cx + P(80) * push, cy + P(80) * push), fill=(40, 30, 25, 255), outline=(160, 160, 170, 255), width=P(8))
    c = over_layer(c, im)
    g, dg = layer(); r = P(60) * push * (0.9 + 0.1 * math.sin(T * 3)); dg.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 120, 40, 220))
    c = add_layer(c, g)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); E.text(d2, (E.W * 0.4, E.H * 0.13), "NASA GEER: 60 DAYS, NO COOLING", 54, WHITE, stroke=3)
        dd = min(60, int(60 * ease(t / 0.8))); E.text(d2, (E.W * 0.5, E.H * 0.9), f"DAY {dd}", 64, GREEN, stroke=3)
    return c, hud

def s_rise(t, dur, ex):
    k = ease(t / 0.8)
    if k < 0.55:
        q = k / 0.55; c = descent_sky(t, dur, lerp(0.5, 1.0, q))
        c = c * (1 - q * 0.4) + np.array([0.6, 0.45, 0.25], np.float32) * q * 0.5
    else:
        c = cloud_deck(t, dur, hy=lerp(0.3, 0.6, (k - 0.55) / 0.45))
    return c, None

def s_floatair(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.8, dim=0.6)
    c = c * 0.6 + np.array([0.18, 0.11, 0.05], np.float32)
    im, d = layer(); rng = random.Random(8)
    for i in range(90):
        x = rng.uniform(0, E.W); y = rng.uniform(0, E.H) + P(6) * math.sin(T + i); r = rng.uniform(P(8), P(18))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(140, 90, 50, 120))
    c = add_layer(c, im, glow=False)
    k = ease(t / 0.8); bx, by = E.W * 0.5, lerp(E.H * 0.85, E.H * 0.4, k)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); r = P(150)
        d2.ellipse((bx - r, by - r, bx + r, by + r), fill=(60, 140, 255, 200), outline=(200, 230, 255, 255), width=P(5))
        E.text(d2, (bx, by - P(20)), "EARTH AIR", 40, WHITE, stroke=2); E.text(d2, (bx, by + P(30)), "N₂ + O₂ = 29", 32, WHITE, stroke=2)
        E.text(d2, (E.W * 0.17, E.H * 0.85), "CO₂ = 44", 52, (230, 170, 110), stroke=3)
        E.text(d2, (E.W * 0.8, E.H * 0.42), "LIGHTER → FLOATS", 44, YEL, stroke=3)
    return c, hud

def s_havoc(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.62)
    im, d = layer(True); habitat(d, E.W * 0.5 + P(40) * math.sin(T * 0.2), E.H * 0.34 + P(10) * math.sin(T * 0.5), 1.3 + 0.15 * ease(t)); c = over_layer(c, im)
    return c, hudtext([(E.W * 0.5, E.H * 0.09, "NASA HAVOC: 2 CREW · UP TO 30 DAYS · 50 km", 46, WHITE, 0.05), (E.W * 0.5, E.H * 0.85, "AIR LIFTS ~⅓ AS MUCH AS HELIUM", 44, YEL, 0.4)])(t)

def s_entry(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.7)
    im, d = layer(True); a = ease(t / 0.3); b = ease((t - 0.3) / 0.25); inf = ease((t - 0.5) / 0.45)
    if t < 0.32:
        x, y = lerp(E.W * 0.1, E.W * 0.55, a), lerp(-P(50), E.H * 0.35, a)
        g, dg = layer(); E.streak(dg, x - P(300), y - P(260), x, y, (255, 160, 60), P(26), head=P(20)); c = add_layer(c, g, gain=1.2)
    else:
        cx, cy = E.W * 0.55, E.H * 0.35 + P(40) * b
        if inf < 0.05: parachute(d, cx, cy - P(160), 0.8)
        else:
            s = 0.25 + 0.95 * inf; habitat(d, cx, cy - P(60) * s, s)
    c = over_layer(c, im)
    return c, hudtext([(E.W * 0.5, E.H * 0.9, "HEAT SHIELD → PARACHUTE → INFLATE", 46, WHITE, 0.05)])(t)

def s_vega(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.6, side=0.05)
    im, d = layer(True)
    for i, (x0, y0) in enumerate(((0.3, 0.3), (0.68, 0.24))):
        x = E.W * (x0 + 0.04 * t); y = E.H * y0 + P(10) * math.sin(T * 0.8 + i)
        d.ellipse((x - P(55), y - P(55), x + P(55), y + P(55)), fill=(235, 235, 240, 255)); d.line((x, y + P(55), x, y + P(170)), fill=(120, 120, 120, 255), width=P(3))
        d.rectangle((x - P(12), y + P(170), x + P(12), y + P(200)), fill=(170, 170, 180, 255))
    c = over_layer(c, im)
    return c, hudtext([(E.W * 0.5, E.H * 0.1, "VEGA 1 & 2 · 1985 · ~54 km · ~46 HOURS", 50, WHITE, 0.05)])(t)

def s_solar(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.75, sun=(E.W * 0.85, E.H * 0.15, P(160)))
    im, d = layer(True); habitat(d, E.W * 0.45, E.H * 0.5, 1.9, panels=True); c = over_layer(c, im)
    g, dg = layer(); q = (T * 0.5) % 1; x = E.W * (0.2 + 0.5 * q); dg.ellipse((x - P(30), E.H * 0.2 - P(8), x + P(30), E.H * 0.2 + P(8)), fill=(255, 255, 230, 200))
    c = add_layer(c, g)
    return c, hudtext([(E.W * 0.3, E.H * 0.1, "SUNLIGHT ~1.9× EARTH'S", 54, YEL, 0.05), (E.W * 0.3, E.H * 0.85, "RADIATION SHIELD ≈ EARTH SEA LEVEL", 42, WHITE, 0.4)])(t)

def s_inside(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.62, sun=(E.W * 0.2, E.H * 0.35, P(120)))
    im, d = layer(True); s = lerp(1.2, 2.6, ease(t)); habitat(d, E.W * 0.5, E.H * 0.3 - P(80) * (s - 1.2), s, lit=0.6 + 0.4 * math.sin(T * 2) ** 2); c = over_layer(c, im)
    return c, None

def s_lapse(t, dur, ex):
    T = t * dur; c = descent_sky(t, dur, 0.6)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); x0, y0, y1 = E.W * 0.15, E.H * 0.15, E.H * 0.85
        for i in range(40):
            q = i / 39; col = (int(lerp(255, 255, q)), int(lerp(220, 60, q)), int(lerp(150, 20, q)), 200)
            d.rectangle((x0, lerp(y0, y1, q), x0 + P(60), lerp(y0, y1, (i + 1) / 39)), fill=col)
        for km, tc in ((50, "75°C"), (45, "~110°C"), (40, "~145°C")):
            y = lerp(y0, y1, (50 - km) / 10); d.line((x0 + P(70), y, x0 + P(110), y), fill=WHITE, width=P(3))
            d.text((x0 + P(120), y), f"{km} km   {tc}", font=E.F(40, "m"), fill=WHITE, anchor="lm")
        hy = lerp(y0, y1, 0.5 + 0.35 * math.sin(T * 0.7)); d.text((x0 - P(20), hy), "◀", font=E.F(40), fill=YEL, anchor="rm")
        E.text(d, (E.W * 0.68, E.H * 0.4), "≈ 7–8°C HOTTER", 70, ORANGE, stroke=4); E.text(d, (E.W * 0.68, E.H * 0.5), "PER km DOWN", 52, WHITE, stroke=3)
        E.text(d, (E.W * 0.68, E.H * 0.64), "ALTITUDE = THERMOSTAT", 46, YEL, stroke=3)
    return c, hud

def s_acid(t, dur, ex):
    T = t * dur; c = E.sky_gradient((150, 145, 130), (110, 105, 95))
    n = ptex("skin", 2.6, 81, 256)
    small = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((E.W, E.H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
    c = c * (0.8 + 0.3 * small)
    im, d = layer(True); rng = random.Random(12)
    for i in range(70):
        st = rng.uniform(0, 0.8); k = ease((t - st) / 0.2)
        if k <= 0: continue
        x = rng.uniform(0, E.W); y = rng.uniform(0, E.H) + P(40) * max(0, t - st); r = rng.uniform(P(8), P(28)) * k
        d.ellipse((x - r * 1.6, y - r * 1.6, x + r * 1.6, y + r * 1.6), fill=(90, 75, 50, int(120 * max(0, t - st))))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(215, 205, 150, 200)); d.ellipse((x - r * 0.5, y - r * 0.6, x - r * 0.1, y - r * 0.2), fill=(255, 255, 240, 230))
    c = over_layer(c, im)
    return c, hudtext([(E.W * 0.5, E.H * 0.14, "SULFURIC ACID", 70, YEL, 0.05)])(t)

def s_suit(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.7, dim=0.85)
    im, d = layer(); rng = random.Random(3)
    for i in range(80):
        x = rng.uniform(0, E.W); y = (rng.uniform(0, E.H) + T * P(500) * rng.uniform(0.6, 1.2)) % E.H
        d.line((x, y, x - P(30), y + P(16)), fill=(240, 230, 170, 120), width=P(2))
    c = add_layer(c, im, glow=False)
    im2, d2 = layer(True); x = E.W * (0.4 + 0.05 * t); y = E.H * 0.75
    d2.rectangle((0, y, E.W, y + P(20)), fill=(70, 70, 75, 255))
    d2.ellipse((x - P(40), y - P(320), x + P(40), y - P(240)), fill=(240, 240, 235, 255)); d2.ellipse((x - P(26), y - P(305), x + P(22), y - P(265)), fill=(220, 160, 60, 255))
    d2.rounded_rectangle((x - P(55), y - P(245), x + P(55), y - P(110)), P(20), fill=(235, 235, 228, 255))
    d2.rectangle((x - P(80), y - P(230), x - P(50), y - P(140)), fill=(160, 160, 165, 255))
    d2.rectangle((x - P(45), y - P(115), x - P(10), y), fill=(225, 225, 218, 255)); d2.rectangle((x + P(10), y - P(115), x + P(45), y), fill=(225, 225, 218, 255))
    c = over_layer(c, im2)
    return c, hudtext([(E.W * 0.72, E.H * 0.25, "ACID-PROOF SUIT", 52, WHITE, 0.05), (E.W * 0.72, E.H * 0.33, "+ OWN OXYGEN", 44, CYAN, 0.25), (E.W * 0.72, E.H * 0.41, "NO PRESSURE SUIT NEEDED", 38, GREEN, 0.45)])(t)

def s_acidrain(t, dur, ex):
    T = t * dur; c = descent_sky(t, dur, 0.75)
    im, d = layer(); rng = random.Random(5)
    for i in range(160):
        x = rng.uniform(0, E.W); y = (rng.uniform(0, E.H * 0.7) + T * P(260) * rng.uniform(0.7, 1.2)) % (E.H * 0.7)
        fade = max(0, 1 - y / (E.H * 0.6)); d.line((x, y, x, y + P(26)), fill=(250, 240, 180, int(200 * fade)), width=P(2))
    c = add_layer(c, im, glow=False)
    return c, hudtext([(E.W * 0.5, E.H * 0.85, "ACID RAIN EVAPORATES BEFORE THE GROUND", 46, WHITE, 0.1)])(t)

def s_checklist(t, dur, ex):
    c = cloud_deck(t, dur, hy=0.6, dim=0.45)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); x0, y0 = E.W * 0.3, E.H * 0.24
        d.rounded_rectangle((x0 - P(40), y0 - P(60), x0 + P(780), y0 + P(520)), P(20), fill=(0, 0, 0, 160), outline=(255, 255, 255, 120), width=P(2))
        for i, s in enumerate(["SEAL 4", "PANEL 12", "VALVE 2", "WATER RECYCLER", "SUIT GLOVE 1"]):
            bad = t > 0.15 + i * 0.15; y = y0 + i * P(95)
            d.rectangle((x0, y, x0 + P(50), y + P(50)), outline=WHITE, width=P(3))
            if bad: d.line((x0 + P(8), y + P(8), x0 + P(42), y + P(42)), fill=RED, width=P(6)); d.line((x0 + P(42), y + P(8), x0 + P(8), y + P(42)), fill=RED, width=P(6))
            d.text((x0 + P(80), y + P(25)), s, font=E.F(46, "m"), fill=RED if bad else WHITE, anchor="lm")
    return c, hud

def s_phosphine(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.65, dim=0.8)
    g, d = layer(); cx, cy = E.W * 0.5, E.H * 0.38; a0 = T * 0.6
    d.ellipse((cx - P(70), cy - P(70), cx + P(70), cy + P(70)), fill=(255, 170, 60, 230))
    for i in range(3):
        a = a0 + i * 2 * math.pi / 3; x, y = cx + P(150) * math.cos(a), cy + P(70) * math.sin(a) + P(60)
        d.line((cx, cy, x, y), fill=(255, 255, 255, 200), width=P(8)); d.ellipse((x - P(40), y - P(40), x + P(40), y + P(40)), fill=(220, 240, 255, 230))
    c = add_layer(c, g)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); E.text(d2, (E.W * 0.5, E.H * 0.38), "P", 70, (60, 30, 0))
        E.text(d2, (E.W * 0.5, E.H * 0.12), "PHOSPHINE (2020)", 52, WHITE, stroke=3)
        k = ease((t - 0.45) / 0.1)
        if k > 0:
            d2.rounded_rectangle((E.W * 0.38, E.H * 0.66, E.W * 0.62, E.H * 0.76), P(12), outline=RED + (int(255 * k),), width=P(8))
            E.text(d2, (E.W * 0.5, E.H * 0.71), "DEBATED", 64, RED[:3] + (int(255 * k),), stroke=3)
    return c, hud

def globe_laps(t, dur, laps_max, label=True):
    T = t * dur; cx, cy = E.W * 0.5, E.H * 0.52
    c, R = venus_globe(t, dur, R=330, cx=cx, cy=cy, push=0.0, spin=0.004)
    im, d = layer(); n = 1 + int(laps_max * ease(t / 0.85))
    for i in range(min(n, laps_max)):
        rr = R * (1.12 + i * 0.05); d.arc((cx - rr, cy - rr * 0.22, cx + rr, cy + rr * 0.22), 0, 180, fill=(255, 214, 0, 200), width=P(4))
    ang = (t * laps_max * 2 * math.pi) % (2 * math.pi); hx, hy = cx + R * 1.12 * math.cos(ang), cy + R * 1.12 * 0.22 * math.sin(ang)
    d.ellipse((hx - P(12), hy - P(12), hx + P(12), hy + P(12)), fill=(255, 255, 255, 255))
    c = add_layer(c, im)
    return c, n

def s_laps(t, dur, ex):
    c, n = globe_laps(t, dur, ex.get("laps", 2))
    txt = ex.get("txt", "LAP %d")
    return c, hudtext([(E.W * 0.5, E.H * 0.1, "WIND ~360 km/h · 1 LAP ≈ 4 DAYS", 48, WHITE, 0.02), (E.W * 0.5, E.H * 0.9, (txt % min(n, ex.get("laps", 2))) if "%d" in txt else txt, 64, YEL, 0.2)])(t)

def s_sunrise(t, dur, ex):
    k = ease(t / 0.8); sy = lerp(E.H * 0.62, E.H * 0.38, k)
    c = cloud_deck(t, dur, hy=0.58, sun=(E.W * 0.5, sy, P(120) + P(60) * k), sky=((int(20 + 30 * k), int(25 + 40 * k), int(60 + 50 * k)), (255, int(170 + 60 * k), int(100 + 60 * k))))
    return c, hudtext([(E.W * 0.5, E.H * 0.85, "← WEST", 64, YEL, 0.3), (E.W * 0.5, E.H * 0.1, "1 GROUND DAY ≈ 117 EARTH DAYS", 46, WHITE, 0.05)])(t)

def s_clocks(t, dur, ex):
    c, _ = venus_globe(t, dur, R=250, cx=E.W * 0.5, cy=E.H * 0.58, push=0.0)
    c = c * 0.6
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        for i, (x, lab, days, col) in enumerate(((E.W * 0.22, "1 SPIN", 243, ORANGE), (E.W * 0.78, "1 YEAR", 225, CYAN))):
            r = P(150); y = E.H * 0.56
            d.ellipse((x - r, y - r, x + r, y + r), outline=col + (255,), width=P(8))
            a = -math.pi / 2 + 2 * math.pi * min(1, ease(t / 0.8) * (225 / days if i == 0 else 1))
            d.line((x, y, x + r * 0.85 * math.cos(a), y + r * 0.85 * math.sin(a)), fill=WHITE, width=P(8))
            E.text(d, (x, y - r - P(50)), lab, 48, col, stroke=2); E.text(d, (x, y + r + P(55)), f"{days} DAYS", 52, WHITE, stroke=3)
    return c, hud

def s_daynight(t, dur, ex):
    T = t * dur; ang = t * 2 * math.pi
    c, R = venus_globe(t, dur, R=330, cx=E.W * 0.45, push=0.0, light=(math.cos(ang), 0.1, math.sin(ang) * 0.5 + 0.2))
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); lvl = 0.5 + 0.5 * math.cos(ang); x, y = E.W * 0.82, E.H * 0.35
        d.rounded_rectangle((x - P(60), y, x + P(60), y + P(300)), P(12), outline=WHITE, width=P(5)); d.rectangle((x - P(28), y - P(20), x + P(28), y), fill=WHITE)
        col = GREEN if lvl > 0.3 else RED
        d.rectangle((x - P(48), y + P(288) - P(276) * max(0.05, lvl), x + P(48), y + P(288)), fill=col + (230,))
        E.text(d, (x, y + P(360)), "~2 DAYS LIGHT · ~2 DAYS DARK", 34, WHITE, stroke=2)
    return c, hud

def s_earthdot(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.7, sky=((2, 3, 10), (120, 90, 70)), dim=0.7)
    g, d = layer(); x, y = E.W * 0.58, E.H * 0.24; r = P(7) * (1 + 0.15 * math.sin(T * 3))
    d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 200, 255, 255)); c = add_layer(c, g, gain=1.6)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); E.text(d2, (x, y + P(50)), "EARTH", 36, (180, 210, 255), stroke=2)
        k = ease((t - 0.3) / 0.6); xx = lerp(x, E.W * 0.3, k); yy = lerp(y, E.H * 0.6, k)
        d2.line((x, y, xx, yy), fill=(150, 200, 255, 160), width=P(3))
        E.text(d2, (E.W * 0.32, E.H * 0.12), "2–14 MIN EACH WAY", 54, WHITE, stroke=3)
    return c, hud

def s_volcano(t, dur, ex):
    T = t * dur; z = ease(t)
    c = surface(t, dur, hy=0.55, dim=0.75, speed=0.01)
    im, d = layer(True); cx = E.W * 0.5; s = 1 + 0.25 * z
    d.polygon([(cx - P(700) * s, E.H * 0.56), (cx - P(90) * s, E.H * 0.56 - P(260) * s), (cx + P(90) * s, E.H * 0.56 - P(260) * s), (cx + P(700) * s, E.H * 0.56)], fill=(80, 45, 25, 255))
    c = over_layer(c, im)
    g, dg = layer(); r = P(80) * s * (0.85 + 0.15 * math.sin(T * 4)); y = E.H * 0.56 - P(260) * s
    dg.ellipse((cx - r, y - r * 0.35, cx + r, y + r * 0.35), fill=(255, 110, 30, 255))
    for i in range(5):
        yy = y - P(50) - ((T * P(30) + i * P(60)) % P(300)); rr = P(60) + i * P(20)
        dg.ellipse((cx - rr, yy - rr * 0.4, cx + rr, yy + rr * 0.4), fill=(110, 70, 50, 50))
    c = add_layer(c, g)
    return c, hudtext([(E.W * 0.5, E.H * 0.12, "MAAT MONS VENT: CHANGED IN 8 MONTHS (1991)", 44, WHITE, 0.05), (E.W * 0.5, E.H * 0.2, "Herrick & Hensley, Science 2023", 32, YEL, 0.3)])(t)

def s_alarm(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.62)
    if int(T * 2.5) % 2 == 0: c = c * np.array([1.25, 0.7, 0.7], np.float32)
    im, d = layer(True); habitat(d, E.W * 0.5, E.H * 0.34 + P(40) * ease(t), 1.4, leak=1.0); c = over_layer(c, im)
    g, dg = layer(); x0, y0 = E.W * 0.5 + P(320) * 1.4 * 0.55, E.H * 0.34 - P(150) * 1.4 * 0.4
    for i in range(30):
        q = ((T * 1.5 + i / 30) % 1); dg.ellipse((x0 + P(300) * q - P(10), y0 - P(120) * q - P(10), x0 + P(300) * q + P(10) + P(40) * q, y0 - P(120) * q + P(10) + P(40) * q), fill=(255, 255, 255, int(120 * (1 - q))))
    c = add_layer(c, g, glow=False)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); stamp(d2, "SPECULATIVE SCENARIO", t, y=E.H * 0.1, col=(255, 60, 45))
    return c, hud

def s_fall(t, dur, ex):
    """Falling through cloud layers (top-down rush)."""
    T = t * dur; p0, p1 = ex.get("p", (0.0, 1.0)); p = lerp(p0, p1, t)
    tx = ptex("cloud", 2.8, 71); n = tx.shape[0]
    k = ("fallgrid", E.W)
    if k not in _C:
        yy, xx = np.mgrid[0:E.H // 4, 0:E.W // 4].astype(np.float32); _C[k] = (xx * 4 - E.W / 2, yy * 4 - E.H / 2)
    X, Y = _C[k]
    out = np.zeros((E.H // 4, E.W // 4, 3), np.float32)
    for layer_i in range(3):
        z = ((T * 0.35 + layer_i / 3) % 1); zoom = 0.4 + 3.0 * z
        u = (X / (E.H * zoom) * n + layer_i * 97).astype(np.int64) % n; v = (Y / (E.H * zoom) * n + layer_i * 57).astype(np.int64) % n
        a = np.clip((tx[v, u] - 0.35) * 2.2, 0, 1) * math.sin(z * math.pi)
        out = out * (1 - a[..., None] * 0.7) + a[..., None] * 0.9
    cols = [(0.0, (255, 235, 170)), (0.35, (170, 110, 55)), (0.7, (150, 60, 20)), (1.0, (90, 25, 8))]
    tint = np.array(E.ramp(np.array([[p]], np.float32), cols)[0, 0], np.float32)
    out = out * tint * 1.2 + tint * 0.25
    im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).resize((E.W, E.H), Image.BILINEAR)
    c = np.asarray(im).astype(np.float32) / 255
    if ex.get("hab"):
        lay, d = layer(True); habitat(d, E.W * 0.5 + P(20) * math.sin(T), E.H * 0.5, 0.6, leak=1.0, lit=0.5); c = over_layer(c, lay)
    hud = None
    if ex.get("temps"):
        def hud(img):
            d = ImageDraw.Draw(img, "RGBA"); tc = int(lerp(75, 360, ease(t)))
            E.text(d, (E.W * 0.5, E.H * 0.45), f"{tc}°C", 170, RED if tc > 200 else ORANGE, stroke=6)
    elif ex.get("note"):
        hud = hudtext([(E.W * 0.5, E.H * 0.18, ex["note"], 50, WHITE, 0.05)])(t)
    return c, hud

def s_lander_fall(t, dur, ex):
    T = t * dur; c = descent_sky(t, dur, 0.7)
    im, d = layer(True); cx = E.W * 0.5 + P(30) * math.sin(T * 0.5); cy = E.H * (0.15 + 0.35 * ease(t))
    parachute(d, cx, cy, 0.6); E.lander(d, cx, cy + P(220), 0.35, heat=ease(t)); c = over_layer(c, im)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); m = int(60 * ease(t / 0.9)); E.text(d2, (E.W * 0.2, E.H * 0.15), f"{m} min", 70, YEL, stroke=3)
        E.text(d2, (E.W * 0.2, E.H * 0.23), "≈ 1 HOUR DOWN", 40, WHITE, stroke=2)
    return c, hud

def s_crash(t, dur, ex):
    T = t * dur; k = ease(t / 0.5)
    c = surface(t, dur, hy=lerp(0.1, 0.45, k), speed=0.0, dim=0.8)
    im, d = layer(True); y = lerp(-P(300), E.H * 0.62, k); s = 1.4 * (1 - 0.25 * ease((t - 0.5) / 0.3))
    habitat(d, E.W * 0.5, y, s, leak=1.0, lit=0.3 * (1 - t)); c = over_layer(c, im)
    if t > 0.5:
        g, dg = layer(); q = ease((t - 0.5) / 0.5); r = P(200) + P(400) * q
        dg.ellipse((E.W * 0.5 - r, E.H * 0.8 - r * 0.25, E.W * 0.5 + r, E.H * 0.8 + r * 0.25), fill=(200, 130, 80, int(120 * (1 - q)))); c = add_layer(c, g, glow=False)
    return c, None

def s_rocket(t, dur, ex):
    T = t * dur; c = cloud_deck(t, dur, hy=0.7)
    im, d = layer(True); cx, cy = E.W * 0.5, E.H * 0.22; habitat(d, cx, cy, 0.9)
    ry = cy + P(260); d.line((cx, cy + P(220), cx, ry), fill=(90, 90, 90, 255), width=P(3))
    d.polygon([(cx - P(30), ry + P(260)), (cx + P(30), ry + P(260)), (cx + P(30), ry + P(60)), (cx, ry), (cx - P(30), ry + P(60))], fill=(235, 235, 240, 255))
    c = over_layer(c, im)
    return c, hudtext([(E.W * 0.75, E.H * 0.4, "ORBIT SPEED", 46, WHITE, 0.05), (E.W * 0.75, E.H * 0.48, "≈ SAME AS EARTH", 54, YEL, 0.2), (E.W * 0.75, E.H * 0.58, "NEVER BUILT", 54, RED, 0.45)])(t)

def s_rewind(t, dur, ex):
    T = t * dur
    if t < 0.5:
        c, _ = s_fall(1 - t * 2, dur * 0.5, {"p": (0.0, 0.9)}); c = c * np.array([0.85, 0.95, 1.1], np.float32)
        lines = np.zeros((E.H, 1, 1), np.float32); lines[::P(6) or 1] = 0.08; c = c + lines
    else:
        c = cloud_deck(t, dur, hy=0.62); im, d = layer(True); habitat(d, E.W * 0.5, E.H * 0.34, 1.3); c = over_layer(c, im)
    return c, hudtext([(E.W * 0.5, E.H * 0.85, "◀◀ DAY 30", 60, WHITE, 0.02)])(t)

def s_verdict(t, dur, ex):
    c = cloud_deck(t, dur, hy=0.6, dim=0.4)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        for i, (x, lab, mark, col, sub, st) in enumerate(((E.W * 0.3, "SURFACE", "✕", RED, "HOURS", 0.05), (E.W * 0.7, "CLOUDS", "✓", GREEN, "30 DAYS, WITH CONSTANT REPAIRS", 0.4))):
            k = ease((t - st) / 0.15)
            if k <= 0: continue
            a = int(255 * k)
            E.text(d, (x, E.H * 0.34), lab, 64, (255, 255, 255, a), stroke=3)
            d.ellipse((x - P(120), E.H * 0.52 - P(120), x + P(120), E.H * 0.52 + P(120)), outline=col + (a,), width=P(12))
            if mark == "✕":
                d.line((x - P(60), E.H * 0.52 - P(60), x + P(60), E.H * 0.52 + P(60)), fill=col + (a,), width=P(16)); d.line((x + P(60), E.H * 0.52 - P(60), x - P(60), E.H * 0.52 + P(60)), fill=col + (a,), width=P(16))
            else:
                d.line((x - P(65), E.H * 0.52, x - P(15), E.H * 0.52 + P(55), x + P(70), E.H * 0.52 - P(60)), fill=col + (a,), width=P(16), joint="curve")
            E.text(d, (x, E.H * 0.73), sub, 40 if len(sub) > 10 else 56, col + (a,), stroke=2)
    return c, hud

def s_question_only(t, dur, ex):
    c, _ = venus_globe(t, dur, R=300, cx=E.W * 0.5, cy=E.H * 0.62, push=0.05); c = c * 0.5
    return c, hudtext([(E.W * 0.5, E.H * 0.3, "WOULD YOU TRUST A BALLOON", 64, WHITE, 0.02), (E.W * 0.5, E.H * 0.4, "OVER A 464°C PLANET?", 64, YEL, 0.15), (E.W * 0.5, E.H * 0.52, "COMMENT BELOW 👇".replace(" 👇", ""), 48, CYAN, 0.35)])(t)

def s_probes(t, dur, ex):
    T = t * dur; c, R = venus_globe(t, dur, R=300, cx=E.W * 0.68, push=0.06)
    im, d = layer(); im2, d2 = layer(True)
    for i, lab in enumerate(("DAVINCI", "VERITAS", "EnVision")):
        k = ease((t - i * 0.12) / 0.7); x = lerp(-P(100), E.W * 0.68 - P(380) + i * P(30), k); y = E.H * (0.3 + i * 0.18) + P(20) * math.sin(T + i)
        E.streak(d, x - P(260), y, x, y, (150, 200, 255), P(6)); d2.rectangle((x - P(14), y - P(10), x + P(14), y + P(10)), fill=(230, 230, 240, 255))
        d2.rectangle((x - P(44), y - P(4), x - P(16), y + P(4)), fill=(70, 100, 180, 255)); d2.rectangle((x + P(16), y - P(4), x + P(44), y + P(4)), fill=(70, 100, 180, 255))
    c = over_layer(add_layer(c, im), im2)
    return c, hudtext([(E.W * 0.3, E.H * 0.12, "NASA + ESA · 2030s", 52, WHITE, 0.05), (E.W * 0.2, E.H * 0.3 - P(50), "DAVINCI", 36, CYAN, 0.2), (E.W * 0.2, E.H * 0.48 - P(50), "VERITAS", 36, CYAN, 0.3), (E.W * 0.2, E.H * 0.66 - P(50), "EnVision", 36, CYAN, 0.4)])(t)

def s_tease(t, dur, ex):
    T = t * dur; c = E.space_bg(T, "blue")
    e = planet("earth_tease", "earth", P(320))
    spin = 0.004 + 0.12 * ease(t)
    E.blit(c, e.render(rot=T * spin, cloud_rot=T * spin * 1.1, light=(-0.6, 0.3, 0.75)), E.W * 0.5, E.H * 0.5)
    return c, hudtext([(E.W * 0.5, E.H * 0.5, "10×", 160, WHITE, 0.3)])(t)

def s_end(t, dur, ex):
    c = E.space_bg(t * dur, "gold")
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((P(160), P(260), P(1120), P(800)), P(20), outline=(255, 255, 255, 230), width=P(6))
        E.text(d, (P(640), P(530)), "NEXT VIDEO", 60)
        d.ellipse((P(1380), P(380), P(1680), P(680)), outline=(255, 255, 255, 230), width=P(6))
        E.text(d, (P(1530), P(530)), "SUBSCRIBE", 44)
    return c, hud

SHOTS = {k[2:]: v for k, v in globals().items() if k.startswith("s_")}
