"""Cinematic shots for Video 1 (Gravity Doubles). Each shot returns (canvas_float, hud_fn)."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
import cz_engine as E
from cz_engine import P, ease, lerp, YEL, WHITE, RED, ORANGE, CYAN

_cache = {}
def planet(key, *a, **k):
    if key not in _cache: _cache[key] = E.Planet(*a, **k)
    return _cache[key]
def limb(key, *a, **k):
    if key not in _cache: _cache[key] = E.Limb(*a, **k)
    return _cache[key]

def layer(rgba=False):
    """Additive layers are RGB-on-black (PIL blends RGBA draws onto RGB correctly); use rgba=True for silhouettes."""
    if rgba:
        im = Image.new("RGBA", (E.W, E.H), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
    im = Image.new("RGB", (E.W, E.H), (0, 0, 0)); return im, ImageDraw.Draw(im, "RGBA")

def add_layer(canvas, im, glow=True, gain=1.0):
    """Additively blend a PIL RGBA layer (with optional glow) into the float canvas."""
    from PIL import ImageFilter
    a = np.asarray(im).astype(np.float32) / 255
    rgb = (a[..., :3] * a[..., 3:4] if a.shape[2] == 4 else a) * gain
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(P(10)))
        ga = np.asarray(g).astype(np.float32) / 255
        rgb = rgb + (ga[..., :3] * ga[..., 3:4] if ga.shape[2] == 4 else ga) * 0.9 * gain
    return canvas + rgb

def over_layer(canvas, im):
    a = np.asarray(im).astype(np.float32) / 255
    return canvas * (1 - a[..., 3:4]) + a[..., :3] * a[..., 3:4]

# ---------------------------------------------------------------- base shots
def earth_orbit(t, dur, cx=None, cy=None, R=400, push=0.08, light=(-0.6, 0.3, 0.75), pal="blue", night=1.0, spin=0.004):
    T = t * dur; c = E.space_bg(T, pal)
    e = planet("earth%d" % R, "earth", R)
    spr = e.render(rot=0.15 + T * spin, cloud_rot=0.17 + T * spin * 1.35, light=light, night=night)
    sc = 1 + push * ease(t)
    E.blit(c, spr, cx if cx is not None else E.W * 0.55, cy if cy is not None else E.H * 0.52, sc)
    return c, sc * R

def earth_limb(t, dur, atmo=1.0, pal="blue", light=(0.15, 0.75, 0.45), rise=40):
    T = t * dur; c = E.space_bg(T, pal, drift=(40, 0))
    L = limb("limb", "earth", P(2600), P(800), atmo_k=0.75)
    L.draw(c, E.W / 2, rot=0.3 + T * 0.003, cloud_rot=0.32 + T * 0.004, light=light, atmo_scale=atmo, dy=P(rise) * (1 - ease(t)))
    return c

def moon_sprite(R, key="moon"):
    return planet(key + str(R), "moon", R, atmo=(0, 0, 0), atmo_k=0.0, halo=0.02)

# ---------------------------------------------------------------- scene shots
def s_earth_calm(t, dur, ex):
    c, _ = earth_orbit(t, dur, R=P(400), push=0.12); return c, None

def s_premise(t, dur, ex):
    c, _ = earth_orbit(t, dur, cx=E.W * 0.62, R=P(380))
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); s = "EARTH'S MASS  ×2  EVERY 24 HOURS"; n = int(len(s) * min(1, t * 2.2))
        E.text(d, (E.W * 0.33, E.H * 0.42), s[:n], 58, WHITE, stroke=3)
        if t > 0.45: E.text(d, (E.W * 0.33, E.H * 0.5), "speculative premise  ·  real physics after that", 32, YEL)
    return c, hud

def s_rules(t, dur, ex):
    c, _ = earth_orbit(t, dur, cx=E.W * 0.7, R=P(360), push=0.05)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        for i, line in enumerate(["ONLY EARTH GETS HEAVIER", "SUN AND MOON UNCHANGED", "EARTH STAYS THE SAME SIZE"]):
            k = ease((t - 0.1 - i * 0.2) / 0.12)
            if k <= 0: continue
            y = E.H * (0.3 + i * 0.12); x = P(110) - P(40) * (1 - k)
            d.rectangle((x - P(20), y - P(34), x - P(12), y + P(34)), fill=CYAN + (int(255 * k),))
            d.text((x + P(10), y), line, font=E.F(46), fill=(255, 255, 255, int(255 * k)), anchor="lm")
    return c, hud

def iss_traj(cx, cy, Rr):
    ro = Rr * 1.12; a = ro * 2 / 3; b = math.sqrt(a * a - (ro - a) ** 2)
    return [(cx + b * math.sin(math.radians(i)), (cy - ro / 3) - a * math.cos(math.radians(i))) for i in range(0, 181, 2)], ro

def s_iss_fall(t, dur, ex):
    cx, cy = E.W * 0.42, E.H * 0.56
    c, Rr = earth_orbit(t, dur, cx=cx, cy=cy, R=P(380), push=0.03)
    pts, ro = iss_traj(cx, cy, Rr)
    k = ease(t / 0.85); n = max(2, int(len(pts) * k)); seg = pts[:n]
    im, d = layer()
    d.ellipse((cx - ro, cy - ro, cx + ro, cy + ro), outline=(120, 200, 255, 70), width=P(2))
    for i in range(1, len(seg)):
        d.line((seg[i - 1], seg[i]), fill=(255, 70, 40, 200), width=P(4))
    px, py = seg[-1]; inside = math.hypot(px - cx, py - cy) < Rr * 1.02
    c = add_layer(c, im)
    im2, d2 = layer(True)
    if inside:
        q = (t * 3) % 1; r = P(14) + P(50) * q; d2.ellipse((px - r, py - r, px + r, py + r), fill=(255, 170, 70, int(180 * (1 - q))))
    else:
        E.station(d2, px, py, 0.35, ang=math.atan2(py - cy, px - cx) + math.pi / 2, glow=max(0, (k - 0.5) * 2))
    c = add_layer(c, im2, gain=1.2) if inside else over_layer(c, im2)
    def hud(img):
        if inside:
            d3 = ImageDraw.Draw(img, "RGBA"); E.text(d3, (px, py - P(70)), "IMPACT", 46, ORANGE, stroke=3)
    return c, hud

def s_crew(t, dur, ex):
    T = t * dur; c = earth_limb(t, dur)
    im, d = layer(True)
    E.station(d, E.W * 0.5 + P(60) * math.sin(T * 0.3), E.H * 0.38 + P(80) * ease(t), 2.4, ang=0.15 * math.sin(T * 0.4), glow=ease((t - 0.5) * 2) * 0.8)
    c = over_layer(c, im)
    if int(T * 2) % 2 == 0: c = c * np.array([1.12, 0.85, 0.85], np.float32)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); E.text(d2, (E.W * 0.5, E.H * 0.13), "INSIDE: STILL WEIGHTLESS", 46, CYAN, stroke=3)
    return c, hud

def s_satellites(t, dur, ex):
    cx, cy = E.W * 0.5, E.H * 0.55
    c, Rr = earth_orbit(t, dur, cx=cx, cy=cy, R=P(360), push=0.06)
    im, d = layer(); rng = random.Random(5)
    for i in range(18):
        ang = rng.uniform(0, 2 * math.pi); r0 = Rr * rng.uniform(1.2, 1.7); st = rng.uniform(0, 0.6)
        k = ease((t - st) / 0.35); r = lerp(r0, Rr * 1.01, k); a2 = ang + k * 0.6
        x, y = cx + r * math.cos(a2), cy + r * math.sin(a2)
        xb, yb = cx + lerp(r0, Rr, max(0, k - 0.15)) * math.cos(a2 - 0.1), cy + lerp(r0, Rr, max(0, k - 0.15)) * math.sin(a2 - 0.1)
        if 0 < k < 1: E.streak(d, xb, yb, x, y, (255, 150, 60), P(6), head=P(4))
        elif k <= 0: d.ellipse((x - P(4), y - P(4), x + P(4), y + P(4)), fill=(230, 230, 255, 255))
    return add_layer(c, im), None

def s_gps(t, dur, ex):
    cx, cy = E.W * 0.42, E.H * 0.52
    c, Rr = earth_orbit(t, dur, cx=cx, cy=cy, R=P(170), push=0.0)
    R0 = Rr * 4.2 / 1.0 * 0.95 if False else P(430)
    k = ease(t / 0.6); rp = lerp(R0, Rr * 1.39, k); a = (R0 + rp) / 2; cc = a - rp; b = math.sqrt(R0 * rp)
    im, d = layer()
    d.ellipse((cx - R0, cy - R0, cx + R0, cy + R0), outline=(120, 140, 200, 90), width=P(2))
    d.ellipse((cx - a + cc, cy - b, cx + a + cc, cy + b), outline=YEL + (230,), width=P(4))
    ang = t * dur * 0.6; sx, sy = cx + cc + a * math.cos(ang), cy + b * math.sin(ang)
    d.ellipse((sx - P(9), sy - P(9), sx + P(9), sy + P(9)), fill=(255, 255, 255, 255))
    c = add_layer(c, im)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA")
        d2.text((cx + R0 + P(24), cy), "20,000 km", font=E.F(38), fill=(210, 210, 230), anchor="lm")
        d2.text((cx - rp - P(24), cy + P(50)), "2,500 km", font=E.F(38), fill=YEL, anchor="rm")
    return c, hud

def s_weight(t, dur, ex):
    if ex.get("bg") == "molten": c = molten(t, dur, cx=E.W * 0.5, cy=E.H * 1.25, R=P(700)) * 0.8
    else: c = earth_limb(t, dur, atmo=ex.get("atmo", 1.0), pal=ex.get("pal", "blue"))
    a, b = ex.get("w", ("70 kg", "140 kg"))
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        E.text(d, (E.W * 0.5, E.H * 0.25), "YOUR WEIGHT", 40, (200, 210, 230))
        k = ease((t - 0.2) / 0.4)
        E.text(d, (E.W * 0.5, E.H * 0.4), a if k < 0.5 else b, 150, WHITE if k < 0.5 else RED, stroke=5)
    return c, hud

def rain(d, t, dur, speed, density=140, seed=2):
    rng = random.Random(seed); T = t * dur
    for i in range(density):
        x = rng.uniform(0, E.W); y0 = rng.uniform(0, E.H); v = speed * rng.uniform(0.8, 1.2)
        y = (y0 + T * v * E.H) % (E.H + P(100)) - P(50); ln = P(30) * speed
        d.line((x, y, x - ln * 0.15, y + ln), fill=(180, 200, 230, 110), width=P(2))

def city_shot(t, dur, sky=((8, 10, 30), (40, 30, 60)), collapse=0.0, moon=None, lit=1.0, glow=None, seed=3):
    c = E.sky_gradient(sky[0], sky[1], glow)
    c += E.space_bg(t * dur, "blue", neb=0.2) * np.linspace(1, 0, E.H, dtype=np.float32)[:, None, None] * 0.6
    if moon:
        R, mx, my, crack = moon
        m = moon_sprite(int(R)); spr = m.render(rot=0.3, light=(-0.4, -0.2, 0.9))
        E.blit(c, spr, mx, my)
    im, d = layer(True); E.city(d, E.H * 0.97, seed=seed, collapse=collapse, lit=lit)
    return over_layer(c, im)

def s_drop(t, dur, ex):
    g = ex.get("g", 2)
    c = city_shot(t, dur)
    im, d = layer(); rain(d, t, dur, 0.35 * math.sqrt(g)); c = add_layer(c, im, glow=False)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA")
        E.text(d2, (E.W * 0.5, E.H * 0.2), "EVERYTHING FALLS FASTER", 54, WHITE, stroke=3)
        E.text(d2, (E.W * 0.5, E.H * 0.3), "fall time ×%.2f   ·   impact energy ×%d" % (1 / math.sqrt(g), g), 42, CYAN, stroke=2)
    return c, hud

def s_plane(t, dur, ex):
    c, Rr = earth_orbit(t, dur, cx=E.W * 0.5, cy=E.H * 0.62, R=P(520), push=0.06, light=(0.9, -0.2, -0.35), night=1.4)
    im, d = layer(); rng = random.Random(9); T = t * dur
    for i in range(40):
        a = rng.uniform(-2.6, -0.5); r = Rr * rng.uniform(0.3, 0.95)
        x, y = E.W * 0.5 + r * math.cos(a) + T * P(6) * rng.uniform(-1, 1), E.H * 0.62 + r * math.sin(a)
        if (T * 2 + i * 0.37) % 1 < 0.5: d.ellipse((x - P(3), y - P(3), x + P(3), y + P(3)), fill=(255, 80, 80, 255))
    c = add_layer(c, im)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); E.text(d2, (E.W * 0.5, E.H * 0.14), "NEEDS 2× LIFT", 54, WHITE, stroke=3)
    return c, hud

def earth_moon(t, dur, frac, ex, roche=False, stretch=1.0, orbits=None):
    T = t * dur; ecx, ecy = E.W * 0.3, E.H * 0.55
    c = E.space_bg(T, "blue")
    e = planet("earth_em", "earth", P(240))
    E.blit(c, e.render(rot=0.2 + T * 0.004, cloud_rot=0.22 + T * 0.005, light=(0.7, -0.2, 0.7)), ecx, ecy)
    mx = lerp(ecx + P(330), E.W * 0.82, frac); my = ecy - P(60) * frac
    mr = P(70) * (1 + (1 - frac) * 0.6)
    m = moon_sprite(int(mr), "moonem"); spr = m.render(rot=0.4, light=(-0.9, -0.1, 0.5), stretch=stretch)
    E.blit(c, spr, mx, my)
    im, d = layer()
    if roche:
        rr = P(240) * 2.6; d.ellipse((ecx - rr, ecy - rr, ecx + rr, ecy + rr), outline=(255, 60, 40, 170), width=P(4))
    if orbits:
        for i, (ecc, col, lab) in enumerate(orbits):
            if t < i * 0.22: continue
            a = P(520) * (1 - ecc / 2); cc = a * ecc; b = a * math.sqrt(1 - ecc * ecc)
            d.ellipse((ecx - cc - a + P(260), ecy - b, ecx - cc + a + P(260), ecy + b), outline=col + (220,), width=P(4))
    c = add_layer(c, im)
    return c, (mx, my, mr)

def s_moon_far(t, dur, ex):
    c, (mx, my, mr) = earth_moon(t, dur, 1.0, ex)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); d.text((mx, my - mr - P(40)), "374,000 km", font=E.F(38), fill=(220, 220, 220), anchor="mm")
    return c, hud

def s_moon_approach(t, dur, ex):
    c, (mx, my, mr) = earth_moon(t, dur, lerp(1.0, 0.45, ease(t / 0.7)), ex)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); E.text(d, (mx, my - mr - P(50)), "TIDAL PULL ~95×", 40, ORANGE, stroke=2)
    return c, hud

def s_moon_orbits(t, dur, ex):
    c, _ = earth_moon(t, dur, 0.45, ex, orbits=[(0.03, (120, 200, 255), "day 1"), (0.25, YEL, "day 2"), (0.78, RED, "day 3")])
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        for i, (lab, col) in enumerate([("DAY 1", (120, 200, 255)), ("DAY 2", YEL), ("DAY 3", RED)]):
            if t >= i * 0.22: d.text((P(110), E.H * 0.25 + i * P(60)), lab, font=E.F(44), fill=col, anchor="lm")
    return c, hud

def s_moon_roche(t, dur, ex):
    c, (mx, my, mr) = earth_moon(t, dur, lerp(0.45, 0.05, ease(t / 0.75)), ex, roche=True)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); E.text(d, (E.W * 0.3 + P(240) * 2.2, E.H * 0.55 - P(240) * 2.3), "ROCHE LIMIT", 40, RED, stroke=2)
    return c, hud

def moon_close(t, dur, crack=0.0, burst=0.0, stretch=1.0):
    T = t * dur; c = E.space_bg(T, "red", neb=0.6)
    R = P(330); cx, cy = E.W * 0.5, E.H * 0.5
    if burst < 0.05:
        m = moon_sprite(R, "moonclose"); E.blit(c, m.render(rot=0.1 + T * 0.01, light=(-0.7, -0.3, 0.65), stretch=stretch), cx, cy)
    im, d = layer(); rng = random.Random(4)
    if crack > 0 and burst < 0.05:
        for i in range(9):
            a = rng.uniform(0, 2 * math.pi); x, y = cx, cy; L = R * 1.05 * crack
            pts = [(x, y)]
            for s in range(8):
                a += rng.uniform(-0.5, 0.5); x += math.cos(a) * L / 8; y += math.sin(a) * L / 8; pts.append((x, y))
            d.line(pts, fill=(255, 170, 60, 255), width=P(5))
    if burst > 0:
        for i in range(260):
            a = rng.uniform(0, 2 * math.pi); sp = rng.uniform(0.2, 1.0); r = R * (0.2 + 1.4 * sp * burst) * rng.uniform(0.6, 1.0)
            x, y = cx + r * math.cos(a) * stretch, cy + r * math.sin(a) / stretch; s = rng.uniform(P(3), P(22)) * (1 - 0.5 * burst)
            col = (200, 195, 185, 255) if rng.random() > 0.35 else (255, 150, 50, 255)
            d.ellipse((x - s, y - s, x + s, y + s), fill=col)
        fl = max(0, 1 - burst * 3); r = R * (0.5 + burst * 2)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 220, 160, int(200 * fl)))
    return add_layer(c, im, gain=1.1)

def s_tidal(t, dur, ex):
    st = 1 + 0.22 * ease(t / 0.8)
    c = moon_close(t, dur, stretch=st)
    im, d = layer(); cx, cy, R = E.W * 0.5, E.H * 0.5, P(330) * st
    d.line((cx - R - P(30), cy, cx - R - P(330), cy), fill=RED + (255,), width=P(16))
    d.polygon([(cx - R - P(330), cy - P(30)), (cx - R - P(330), cy + P(30)), (cx - R - P(390), cy)], fill=RED + (255,))
    d.line((cx + R + P(30), cy, cx + R + P(130), cy), fill=ORANGE + (255,), width=P(10))
    c = add_layer(c, im)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA")
        E.text(d2, (cx - R - P(200), cy - P(70)), "NEAR SIDE", 40, RED, stroke=2); E.text(d2, (cx + R + P(90), cy - P(60)), "FAR SIDE", 40, ORANGE, stroke=2)
    return c, hud

def s_moon_break(t, dur, ex):
    crack = ease(t / 0.45); burst = ease((t - 0.45) / 0.55)
    return moon_close(t, dur, crack=crack, burst=burst), None

def s_collapse(t, dur, ex):
    T = t * dur
    c = city_shot(t, dur, sky=((30, 10, 15), (90, 40, 30)), collapse=ease(t / 0.8) * 0.9, lit=1 - 0.6 * t,
                  moon=(P(150), E.W * 0.55, E.H * 0.26, 0))
    im, d = Image.new("RGBA", (E.W, E.H), (0, 0, 0, 0)), None; d = ImageDraw.Draw(im, "RGBA"); rng = random.Random(3)
    for i in range(160):
        x = rng.uniform(0, E.W); y = E.H * 0.97 - rng.uniform(0, P(260)) * ease(t) - T * P(8) * rng.uniform(0.2, 1)
        r = rng.uniform(P(6), P(30)); d.ellipse((x - r, y - r, x + r, y + r), fill=(120, 100, 90, 40))
    return over_layer(c, im), None

def debris_sky(t, dur, impacts=True, dim=1.0):
    T = t * dur
    c = E.sky_gradient((25, 6, 10), (120, 40, 20), ((255, 120, 40), 0.95, 0.08)) * dim
    im, d = layer()
    d.arc((-E.W * 0.3, E.H * 0.05, E.W * 1.3, E.H * 1.6), 192, 348, fill=(240, 220, 200, 140), width=P(26))
    rng = random.Random(21)
    for i in range(26):
        st = rng.uniform(-0.2, 0.9); k = (t - st) / 0.22
        if k < 0 or k > 1.4: continue
        x0 = rng.uniform(-P(200), E.W); x = x0 + P(380) * min(k, 1); y = E.H * 0.1 + E.H * 0.75 * min(k, 1)
        if k <= 1: E.streak(d, x - P(200), y - P(300), x, y, (255, 170, 70), P(10), head=P(8))
        if impacts and k > 1:
            q = (k - 1) / 0.4; r = P(60) + P(260) * q
            d.ellipse((x - r, E.H * 0.86 - r * 0.45, x + r, E.H * 0.86 + r * 0.25), fill=(255, 150, 60, int(220 * (1 - q))))
    c = add_layer(c, im, gain=dim)
    im2, d2 = layer(True); E.city(d2, E.H * 0.98, seed=5, collapse=0.9, lit=0.0, col=(10, 6, 8))
    return over_layer(c, im2)

def s_debris(t, dur, ex): return debris_sky(t, dur), None

def molten(t, dur, impacts=0.0, R=None, cx=None, cy=None, pal="red"):
    T = t * dur; c = E.space_bg(T, pal, neb=0.7)
    R = R or P(400); m = planet("molten%d" % R, "molten", R, atmo=(1.0, 0.45, 0.15), atmo_k=0.8)
    cx = cx or E.W * 0.55; cy = cy or E.H * 0.52
    E.blit(c, m.render(rot=0.1 + T * 0.005, light=(-0.5, 0.2, 0.8), night=1.0), cx, cy, 1 + 0.05 * ease(t))
    if impacts > 0:
        im, d = layer(); rng = random.Random(11)
        for i in range(int(14 * impacts)):
            st = rng.uniform(0, 0.9); k = (t - st) / 0.15
            if not 0 < k < 1.6: continue
            a = rng.uniform(math.pi * 0.9, math.pi * 2.1); px, py = cx + R * 0.9 * math.cos(a), cy + R * 0.9 * math.sin(a)
            if k < 1:
                sx, sy = px + math.cos(a) * R * 1.2 * (1 - k), py + math.sin(a) * R * 1.2 * (1 - k)
                E.streak(d, sx + math.cos(a) * P(160), sy + math.sin(a) * P(160), sx, sy, (255, 200, 120), P(8), head=P(6))
            else:
                q = (k - 1) / 0.6; r = P(15) + P(90) * q; d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 230, 170, int(230 * (1 - q))))
        c = add_layer(c, im, gain=1.2)
    return c

def s_molten(t, dur, ex): return molten(t, dur, impacts=ex.get("impacts", 0.0)), None

def s_theia(t, dur, ex):
    T = t * dur; cx, cy = E.W * 0.6, E.H * 0.55
    c = molten(t, dur, cx=cx, cy=cy, R=P(360))
    k = ease(t / 0.55); tx = lerp(-P(200), cx - P(330), k); ty = lerp(E.H * 0.15, cy - P(150), k)
    th = planet("theia", "rock", P(170), atmo=(0.6, 0.4, 0.3), atmo_k=0.3)
    if k < 1: E.blit(c, th.render(rot=T * 0.01, light=(0.8, 0.2, 0.6)), tx, ty)
    im, d = layer()
    if k >= 1:
        q = ease((t - 0.55) / 0.45); r = P(80) + P(420) * q
        d.ellipse((tx - r, ty - r, tx + r, ty + r), fill=(255, 240, 200, int(255 * (1 - q))))
        d.ellipse((tx - r * 1.3, ty - r * 1.3, tx + r * 1.3, ty + r * 1.3), outline=(255, 200, 120, int(200 * (1 - q))), width=P(12))
    c = add_layer(c, im, gain=1.3)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA"); E.text(d2, (E.W * 0.22, E.H * 0.14), "4.5 BILLION YEARS AGO", 44, (230, 230, 230), stroke=2)
    return c, hud

def s_tower(t, dur, ex):
    T = t * dur
    c = E.sky_gradient((2, 2, 8), (70, 45, 40), ((255, 130, 60), 0.88, 0.06))
    c += E.space_bg(T, "blue", neb=0.3) * np.linspace(1, 0, E.H, dtype=np.float32)[:, None, None] ** 2
    im, d = layer(True); base = E.H * 0.95; cx = E.W * 0.36; rise = P(60) * (1 - ease(t))
    d.polygon([(cx - P(80), base + rise), (cx + P(80), base + rise), (cx + P(24), E.H * 0.22 + rise), (cx, E.H * 0.05 + rise), (cx - P(24), E.H * 0.22 + rise)], fill=(40, 42, 55, 255))
    for y in range(int(E.H * 0.25), int(base), P(14)):
        w = P(80) * (y - E.H * 0.22) / (base - E.H * 0.22)
        d.line((cx - w * 0.8, y + rise, cx + w * 0.8, y + rise), fill=(255, 210, 140, 60), width=1)
    c = over_layer(c, im)
    hz = np.exp(-((np.linspace(0, 1, E.H, dtype=np.float32) - 0.92) / 0.07) ** 2)[:, None, None] * np.array([0.55, 0.42, 0.35], np.float32)
    c = c + hz * (0.8 + 0.2 * math.sin(T))
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA")
        d2.line((cx + P(30), E.H * 0.1 + rise, E.W * 0.5, E.H * 0.34), fill=(255, 255, 255, 200), width=P(3))
        d2.text((E.W * 0.51, E.H * 0.34), "TOP: thinner air than Everest", font=E.F(42), fill=YEL, anchor="lm")
        d2.line((cx + P(90), E.H * 0.88, E.W * 0.5, E.H * 0.66), fill=(255, 255, 255, 200), width=P(3))
        d2.text((E.W * 0.51, E.H * 0.66), "STREET: 64 atm", font=E.F(42), fill=RED, anchor="lm")
    return c, hud

def s_bacteria(t, dur, ex):
    T = t * dur
    c = E.sky_gradient((4, 20, 12), (2, 10, 8))
    im, d = layer(); rng = random.Random(30 if not ex.get("zoom") else 31)
    zoom = 1 + (0.5 * ease(t) if ex.get("zoom") else 0.1 * t)
    for i in range(120):
        x = E.W / 2 + (rng.uniform(-E.W * 0.6, E.W * 0.6) + P(8) * math.sin(T + i)) * zoom
        y = E.H / 2 + (rng.uniform(-E.H * 0.6, E.H * 0.6) + P(6) * math.cos(T * 0.8 + i)) * zoom
        ang = rng.uniform(0, math.pi) + T * 0.1 * rng.uniform(-1, 1); L = P(28) * zoom * rng.uniform(0.7, 1.3)
        depth = rng.random(); col = (int(90 + 100 * depth), int(200 + 50 * depth), int(120 + 60 * depth), int(110 + 145 * depth))
        d.line((x - L * math.cos(ang), y - L * math.sin(ang), x + L * math.cos(ang), y + L * math.sin(ang)), fill=col, width=int(P(12) * zoom))
    c = add_layer(c, im)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA")
        E.text(d2, (E.W * 0.5, E.H * 0.16), "403,627 × g" if not ex.get("zoom") else "SMALL = STRONG", 72, (170, 255, 190), stroke=4)
        E.text(d2, (E.W * 0.5, E.H * 0.25), "real experiment · Deguchi et al. 2011", 34, (220, 230, 220), stroke=2)
    return c, hud

def s_underwater(t, dur, ex):
    T = t * dur
    c = E.sky_gradient((20, 90, 140), (2, 12, 30))
    im, d = layer(); rng = random.Random(3)
    for i in range(8):
        x = E.W * (0.1 + i * 0.12) + P(60) * math.sin(T * 0.3 + i)
        d.polygon([(x - P(30), 0), (x + P(30), 0), (x + P(220), E.H), (x + P(80), E.H)], fill=(160, 220, 255, 22))
    for i in range(70):
        x = rng.uniform(0, E.W) + P(10) * math.sin(T * 2 + i); y = (rng.uniform(0, E.H) - T * P(70) * rng.uniform(0.5, 1.5)) % E.H
        r = rng.uniform(P(2), P(8)); d.ellipse((x - r, y - r, x + r, y + r), outline=(200, 240, 255, 160), width=1)
    c = add_layer(c, im, glow=False)
    def hud(img):
        d2 = ImageDraw.Draw(img, "RGBA")
        for m in range(0, 31, 10):
            y = E.H * 0.18 + E.H * 0.55 * m / 30; d2.line((E.W * 0.12, y, E.W * 0.17, y), fill=(255, 255, 255, 220), width=P(3))
            d2.text((E.W * 0.11, y), f"{m} m", font=E.F(34, "m"), fill=WHITE, anchor="rm")
        yy = E.H * 0.18 + E.H * 0.55 * ease(t / 0.8); d2.polygon([(E.W * 0.18, yy), (E.W * 0.2, yy - P(14)), (E.W * 0.2, yy + P(14))], fill=YEL)
        E.text(d2, (E.W * 0.62, E.H * 0.42), "4 atm", 140, YEL, stroke=5); E.text(d2, (E.W * 0.62, E.H * 0.56), "AT SEA LEVEL", 50, WHITE, stroke=3)
    return c, hud

def s_greyout(t, dur, ex):
    c = earth_limb(t, dur)
    k = 0.92 * ease(t / 0.85); T = t * dur
    yy, xx = np.mgrid[0:E.H:4, 0:E.W:4].astype(np.float32)
    dd = np.sqrt(((xx - E.W / 2) / (E.W / 2)) ** 2 + ((yy - E.H / 2) / (E.H / 2)) ** 2)
    m = np.clip((dd - (1.3 - 1.3 * k)) * 2.5, 0, 1); m = np.maximum(m, k * 0.6)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((E.W, E.H), Image.BILINEAR)).astype(np.float32)[..., None] / 255
    pulse = 0.5 + 0.5 * math.sin(T * 7)
    return c * (1 - m) + m * np.array([0.12, 0.0, 0.0], np.float32) * pulse, None

def s_blood(t, dur, ex):
    T = t * dur; c = E.sky_gradient((25, 2, 6), (5, 0, 2))
    beat = max(0, math.sin(T * 7)) ** 6
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); x = E.W * 0.38; top, bot = E.H * 0.18, E.H * 0.78
        d.rounded_rectangle((x - P(40), top, x + P(40), bot), P(30), outline=(255, 120, 120, 200), width=P(4))
        g = 1 + 3 * ease(t / 0.8); level = max(0.02, 1 - (g - 1) / 3)
        d.rounded_rectangle((x - P(32), bot - (bot - top) * level, x + P(32), bot - P(6)), P(24), fill=(220, 30, 40, 230))
        E.text(d, (x + P(80), top), "BRAIN", 44, WHITE, "lm", stroke=2); E.text(d, (x + P(80), bot), "HEART", 44, WHITE, "lm", stroke=2)
        r = P(40) * (1 + 0.25 * beat); d.ellipse((x - r, bot - r, x + r, bot + r), fill=(255, 60, 70, 255))
        E.text(d, (E.W * 0.7, E.H * 0.42), f"{g:.1f} g", 120, YEL, stroke=4)
        E.text(d, (E.W * 0.7, E.H * 0.56), "pressure at brain → 0", 40, (255, 180, 180), stroke=2)
    return c, hud

def s_flat(t, dur, ex):
    c = city_shot(t, dur, lit=0.8); return c, None

def s_speculative(t, dur, ex):
    c = city_shot(t, dur, sky=((10, 6, 20), (50, 25, 40)), lit=0.4)
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((E.W * 0.32, E.H * 0.12, E.W * 0.68, E.H * 0.21), P(14), fill=(255, 214, 0, 230))
        E.text(d, (E.W * 0.5, E.H * 0.165), "SPECULATIVE ESTIMATE", 48, (0, 0, 0))
    return c, hud

# ---------------------------------------------------------------- HUD-over-cinematic (legacy diagram functions, restyled)
LEG = None
def legacy_hud(name, t, dur, ex, dim=0.55):
    def hud(img):
        lay = Image.new("RGBA", (E.W, E.H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay, "RGBA")
        LEG.EX = ex; LEG.R[name](lay, d, t, dur)
        E.overlay_glow(img, lay, glow=8, strength=0.9)
    return hud

def s_hud(t, dur, ex):
    bg = ex.get("bg", "limb")
    if bg == "limb": c = earth_limb(t, dur, atmo=ex.get("atmo", 1.0))
    elif bg == "debris": c = debris_sky(t, dur, dim=0.5)
    elif bg == "molten": c = molten(t, dur, cx=E.W * 0.8, R=P(300))
    elif bg == "city": c = city_shot(t, dur, sky=((40, 10, 12), (100, 40, 25)), collapse=0.6, lit=0.3)
    elif bg == "red": c = E.space_bg(t * dur, "red")
    else: c = E.space_bg(t * dur, "teal")
    return c * ex.get("dim", 0.55), legacy_hud(ex["hud"], t, dur, ex)

def s_venus(t, dur, ex):
    T = t * dur; c = E.space_bg(T, "gold")
    v = planet("venus_tease", "venus", P(330), atmo=(1.0, 0.8, 0.45), atmo_k=0.9)
    E.blit(c, v.render(rot=T * 0.003, light=(-0.6, 0.2, 0.75)), E.W * 0.5, E.H * 0.48, 1 + 0.08 * ease(t))
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA"); E.text(d, (E.W * 0.5, E.H * 0.48), "30 DAYS", 130, WHITE, stroke=6)
    return c, hud

def s_end(t, dur, ex):
    c = E.space_bg(t * dur, "blue")
    def hud(img):
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle((P(160), P(260), P(1120), P(800)), P(20), outline=(255, 255, 255, 230), width=P(6))
        E.text(d, (P(640), P(530)), "NEXT VIDEO", 60)
        d.ellipse((P(1380), P(380), P(1680), P(680)), outline=(255, 255, 255, 230), width=P(6))
        E.text(d, (P(1530), P(530)), "SUBSCRIBE", 44)
    return c, hud

SHOTS = {k[2:]: v for k, v in globals().items() if k.startswith("s_")}
