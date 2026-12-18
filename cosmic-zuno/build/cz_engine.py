"""Cosmic Zuno cinematic engine: procedural space visuals rendered with numpy + PIL.

Everything here is resolution independent (scaled from a 1920x1080 design grid).
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1920, 1080
S = 1.0
def setup(w, h):
    global W, H, S
    W, H, S = w, h, w / 1920
def P(v): return int(round(v * S))
def ease(t): t = max(0., min(1., t)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t

FB = "/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
FR = "/usr/share/fonts/opentype/inter/InterDisplay-Regular.otf"
FM = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"
_fc = {}
def F(size, kind="b"):
    k = (size, kind, S)
    if k not in _fc:
        path = {"b": FB, "r": FR, "m": FM}[kind]
        try: _fc[k] = ImageFont.truetype(path, max(8, int(size * S)))
        except OSError: _fc[k] = ImageFont.truetype(FB, max(8, int(size * S)))
    return _fc[k]

YEL, WHITE, RED, ORANGE, CYAN = (255, 214, 0), (245, 245, 245), (255, 60, 45), (255, 150, 40), (110, 220, 255)

# ------------------------------------------------------------------ noise
def fbm(h, w, beta=2.2, seed=0):
    """Periodic fractal noise via FFT (tiles seamlessly in both axes). Returns 0..1 float32."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h)[:, None]; fx = np.fft.fftfreq(w)[None, :]
    f = np.sqrt(fx * fx + fy * fy); f[0, 0] = 1
    spec = (rng.normal(size=(h, w)) + 1j * rng.normal(size=(h, w))) / f ** (beta / 2)
    spec[0, 0] = 0
    n = np.real(np.fft.ifft2(spec)).astype(np.float32)
    n -= n.min(); n /= n.max() + 1e-9
    return n

def ramp(v, stops):
    """Map 0..1 array through color stops [(pos,(r,g,b)),...] -> float RGB 0..1."""
    out = np.zeros(v.shape + (3,), np.float32)
    pos = np.array([s[0] for s in stops], np.float32); cols = np.array([s[1] for s in stops], np.float32) / 255
    for c in range(3): out[..., c] = np.interp(v, pos, cols[:, c])
    return out

# ------------------------------------------------------------------ textures (equirectangular)
TEX = {}
def tex(name):
    if name in TEX: return TEX[name]
    th, tw = 1024, 2048
    if name == "earth":
        hgt = fbm(th, tw, 3.1, 1) * 0.8 + fbm(th, tw, 2.2, 2) * 0.2
        hgt = (hgt - hgt.min()) / (hgt.max() - hgt.min())
        lat = np.abs(np.linspace(-1, 1, th, dtype=np.float32))[:, None]
        sea = float(np.quantile(hgt, 0.66)); hgt = hgt * 0.999
        moist = fbm(th, tw, 2.5, 4)
        dry = np.clip((moist - 0.45) * 3 + (np.abs(lat - 0.3) < 0.12) * 0.3, 0, 1)
        h2 = np.clip((hgt - sea) / (1 - sea), 0, 1)
        green = ramp(h2, [(0, (30, 62, 28)), (0.4, (55, 80, 38)), (0.75, (95, 90, 70)), (1, (200, 200, 200))])
        desert = ramp(h2, [(0, (150, 125, 80)), (0.5, (175, 145, 100)), (0.8, (130, 110, 90)), (1, (210, 205, 200))])
        land = green * (1 - dry[..., None]) + desert * dry[..., None]
        ocean = ramp(np.clip(hgt / sea, 0, 1), [(0, (3, 12, 40)), (0.85, (8, 32, 85)), (1, (25, 75, 125))])
        isl = (hgt > sea)[..., None]
        rgb = np.where(isl, land, ocean)
        ice = np.clip((lat - 0.8) * 7, 0, 1)[..., None] * np.ones((1, tw, 1), np.float32)
        rgb = (rgb * (1 - ice) + ice * 0.92).astype(np.float32)
        spec = (~isl[..., 0]).astype(np.float32)
        lights = (fbm(th, tw, 0.4, 7) > 0.74) * isl[..., 0] * (fbm(th, tw, 2.0, 8) > 0.45) * (lat < 0.7)
        emis = (lights[..., None] * np.array([1.0, 0.72, 0.35], np.float32) * 0.8).astype(np.float32)
        c = fbm(th, tw, 3.0, 3) * 0.8 + fbm(th, tw, 2.3, 5) * 0.2
        q = float(np.quantile(c, 0.62)); clouds = np.clip((c - q) / (c.max() - q) * 2.2, 0, 1).astype(np.float32) ** 0.8
        TEX[name] = dict(rgb=rgb, spec=spec, emis=emis, clouds=clouds)
    elif name == "moon":
        b = fbm(th, tw, 2.4, 11)
        rgb = ramp(b, [(0, (70, 70, 72)), (0.5, (150, 148, 145)), (1, (205, 203, 198))])
        rng = np.random.default_rng(5); yy, xx = np.mgrid[0:th, 0:tw]
        for _ in range(140):
            cx, cy, r = rng.integers(0, tw), rng.integers(30, th - 30), rng.integers(3, 26)
            dx = np.minimum(np.abs(xx - cx), tw - np.abs(xx - cx)); d = np.sqrt(dx * dx + (yy - cy) ** 2) / r
            rim = np.exp(-((d - 1) ** 2) * 18) * 0.25; bowl = np.clip(1 - d, 0, 1) * -0.18
            rgb += (rim + bowl)[..., None]
        mare = np.clip((fbm(th, tw, 3.0, 12) - 0.55) * 4, 0, 1)[..., None]
        rgb = np.clip(rgb * (1 - 0.35 * mare), 0, 1)
        TEX[name] = dict(rgb=rgb)
    elif name == "molten":
        crust = fbm(th, tw, 2.4, 21); cr = np.abs(fbm(th, tw, 1.6, 22) - 0.5) * 2
        glow = np.clip((0.12 - cr) / 0.12, 0, 1) ** 1.5 + np.clip((crust - 0.7) * 3, 0, 1)
        rgb = ramp(crust, [(0, (25, 12, 10)), (1, (70, 35, 25))])
        emis = glow[..., None] * np.array([1.0, 0.42, 0.08], np.float32) * 1.6
        TEX[name] = dict(rgb=rgb, emis=emis)
    elif name == "venus":
        yy = np.linspace(0, 1, th)[:, None]
        n = fbm(th, tw, 2.0, 31); warp = fbm(th, tw, 2.8, 32)
        band = np.sin((yy * 9 + warp * 2.5 + n * 0.6) * math.pi) * 0.5 + 0.5
        rgb = ramp(band * 0.6 + n * 0.4, [(0, (170, 120, 60)), (0.5, (225, 190, 120)), (1, (250, 230, 180))])
        TEX[name] = dict(rgb=rgb)
    elif name == "rock":
        b = fbm(th, tw, 2.4, 41)
        TEX[name] = dict(rgb=ramp(b, [(0, (120, 70, 50)), (1, (200, 140, 100))]))
    return TEX[name]

# ------------------------------------------------------------------ planet renderer
class Planet:
    def __init__(self, name, R, atmo=(0.35, 0.6, 1.0), atmo_k=1.0, halo=0.14, window=None):
        """window=(x0, y0, w, h) in pixels relative to the planet centre; default = whole disk."""
        self.t = tex(name); self.R = R; self.atmo = np.array(atmo, np.float32); self.atmo_k = atmo_k
        self.halo = halo; self.name = name
        pad = int(R * halo) + 2; self.pad = pad
        if window is None: window = (-(R + pad), -(R + pad), 2 * (R + pad), 2 * (R + pad))
        wx0, wy0, ww, wh = window; self.window = window
        yy, xx = np.mgrid[0:wh, 0:ww].astype(np.float32)
        x = (xx + wx0 + 0.5) / R; y = (yy + wy0 + 0.5) / R
        d = np.sqrt(x * x + y * y)
        self.cov = np.clip((1 - d) * R + 0.5, 0, 1)
        inside = d < 1.0 + 1.0 / R
        self.idx = np.nonzero(inside)
        xi, yi = x[inside], y[inside]
        nz = np.sqrt(np.clip(1 - xi * xi - yi * yi, 0, 1))
        self.nx, self.ny, self.nz = xi, -yi, nz
        th_, tw_ = self.t["rgb"].shape[:2]; self.th, self.tw = th_, tw_
        lat = np.arcsin(np.clip(yi, -1, 1)); lon = np.arctan2(xi, nz)
        self.v = np.clip(((lat / math.pi + 0.5) * (th_ - 1)).astype(np.int32), 0, th_ - 1)
        self.u0 = (lon / (2 * math.pi)).astype(np.float32)
        hal = (d >= 1.0) & (d < 1 + halo)
        self.hidx = np.nonzero(hal)
        self.hd = d[hal]; self.hx = x[hal] / d[hal]; self.hy = -y[hal] / d[hal]
        self.shape = (wh, ww)

    def render(self, rot=0.0, light=(-0.6, 0.3, 0.75), cloud_rot=None, stretch=1.0, night=1.0, atmo_scale=1.0):
        L = np.array(light, np.float32); L /= np.linalg.norm(L)
        out = np.zeros(self.shape + (4,), np.float32)
        u = ((self.u0 + rot) % 1.0 * (self.tw - 1)).astype(np.int32)
        T = self.t
        col = T["rgb"][self.v, u]
        ndl = self.nx * L[0] + self.ny * L[1] + self.nz * L[2]
        dif = np.clip(ndl * 1.15 + 0.08, 0, 1); dif = dif * dif * (3 - 2 * dif)
        if "clouds" in T and cloud_rot is not None:
            uc = ((self.u0 + cloud_rot) % 1.0 * (self.tw - 1)).astype(np.int32)
            c = T["clouds"][self.v, uc][:, None]; col = col * (1 - c * 0.9) + c * 0.95
        shade = col * (dif[:, None] * 1.05 + 0.02)
        if "spec" in T:
            hv = L + np.array([0, 0, 1], np.float32); hv /= np.linalg.norm(hv)
            sp = np.clip(self.nx * hv[0] + self.ny * hv[1] + self.nz * hv[2], 0, 1) ** 40 * T["spec"][self.v, u] * 0.6
            shade += sp[:, None] * dif[:, None]
        if "emis" in T:
            e = T["emis"][self.v, u] * night
            if self.name == "earth": e = e * np.clip(1 - dif * 1.6, 0, 1)[:, None]
            shade += e
        rim = (1 - self.nz) ** 2.5 * self.atmo_k * atmo_scale
        shade += rim[:, None] * self.atmo[None, :] * (0.25 + dif[:, None])
        shade *= (0.75 + 0.25 * self.nz)[:, None]
        out[self.idx[0], self.idx[1], :3] = shade
        out[self.idx[0], self.idx[1], 3] = self.cov[self.idx]
        # halo
        lit = np.clip(self.hx * L[0] + self.hy * L[1] + 0.35, 0, 1)
        a = np.exp(-(self.hd - 1) / (0.03 * atmo_scale + 1e-4)) * lit * self.atmo_k * atmo_scale * 0.9
        out[self.hidx[0], self.hidx[1], :3] = self.atmo[None, :] * a[:, None]
        out[self.hidx[0], self.hidx[1], 3] = 0  # additive marker
        out[..., 3] = np.maximum(out[..., 3], 0)
        if stretch != 1.0:
            im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")
            im = im.resize((int(self.shape[1] * stretch), int(self.shape[0] / stretch)), Image.BILINEAR)
            out = np.asarray(im).astype(np.float32) / 255
        return out

def blit(canvas, sprite, cx, cy, scale=1.0):
    """Composite planet sprite (premult-ish: alpha=body coverage, rgb outside body is additive halo)."""
    if scale != 1.0:
        im = Image.fromarray((np.clip(sprite, 0, 1) * 255).astype(np.uint8), "RGBA")
        n = max(2, int(sprite.shape[1] * scale)); m = max(2, int(sprite.shape[0] * scale))
        sprite = np.asarray(im.resize((n, m), Image.BILINEAR)).astype(np.float32) / 255
    h, w = sprite.shape[:2]; x0 = int(cx - w / 2); y0 = int(cy - h / 2)
    cx0, cy0 = max(0, x0), max(0, y0); cx1, cy1 = min(W, x0 + w), min(H, y0 + h)
    if cx1 <= cx0 or cy1 <= cy0: return
    sp = sprite[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]; a = sp[..., 3:4]
    reg = canvas[cy0:cy1, cx0:cx1]
    canvas[cy0:cy1, cx0:cx1] = reg * (1 - a) + sp[..., :3]

# ------------------------------------------------------------------ backgrounds
BG = {}
def stars_layer(seed, count, size_px):
    rng = np.random.default_rng(seed)
    w, h = W + P(600), H + P(300)
    a = np.zeros((h, w, 3), np.float32)
    xs = rng.integers(0, w, count); ys = rng.integers(0, h, count)
    b = rng.uniform(0.25, 1.0, count) ** 2
    tint = np.stack([1 - rng.uniform(0, 0.25, count), np.ones(count) * 0.95, 0.9 + rng.uniform(0, 0.1, count)], 1)
    a[ys, xs] = tint * b[:, None]
    if size_px > 1:
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(size_px * S))
        a = np.asarray(im).astype(np.float32) / 255 * (size_px * 2.5)
    return a

def nebula(palette, seed):
    w, h = (W + P(600)) // 4, (H + P(300)) // 4
    n1 = fbm(h, w, 3.0, seed); n2 = fbm(h, w, 2.4, seed + 1)
    m = np.clip((n1 - 0.45) * 2.2, 0, 1) ** 1.6
    c1, c2 = np.array(palette[0], np.float32) / 255, np.array(palette[1], np.float32) / 255
    col = (c1[None, None] * n2[..., None] + c2[None, None] * (1 - n2[..., None])) * m[..., None] * 0.55
    im = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).resize((W + P(600), H + P(300)), Image.BICUBIC).filter(ImageFilter.GaussianBlur(P(6)))
    return np.asarray(im).astype(np.float32) / 255

PALETTES = {"blue": ((60, 90, 200), (120, 40, 160)), "red": ((200, 60, 30), (120, 20, 60)), "gold": ((220, 140, 50), (120, 60, 30)), "teal": ((30, 140, 160), (40, 60, 150))}
def space_bg(t_abs, palette="blue", drift=(30, 12), neb=1.0):
    key = palette
    if key not in BG:
        BG[key] = (nebula(PALETTES[palette], {"blue": 50, "red": 60, "gold": 70, "teal": 80}[palette]),
                   stars_layer(1, int(3000 * S * S) + 300, 0), stars_layer(2, int(500 * S * S) + 60, 1), stars_layer(3, 60, 2))
    nb, s1, s2, s3 = BG[key]
    out = np.zeros((H, W, 3), np.float32)
    for layer, k, mult in ((nb, 0.2, neb), (s1, 0.35, 1.0), (s2, 0.7, 1.0), (s3, 1.2, 1.0)):
        ox = int((P(300) + t_abs * P(drift[0]) * k) % P(600)); oy = int((P(150) + t_abs * P(drift[1]) * k) % P(300))
        out += layer[oy:oy + H, ox:ox + W] * mult
    return out

def sky_gradient(top, bottom, horizon_glow=None):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = np.array(top, np.float32) / 255; b = np.array(bottom, np.float32) / 255
    out = np.broadcast_to(a * (1 - yy) + b * yy, (H, W, 3)).copy()
    if horizon_glow is not None:
        c, y0, spread = horizon_glow
        out += np.exp(-((yy - y0) / spread) ** 2) * np.array(c, np.float32) / 255
    return out

# ------------------------------------------------------------------ effects
def bloom(canvas, thresh=0.75, strength=0.8, radius=18):
    small = canvas[::4, ::4]
    br = np.clip(small - thresh, 0, None)
    im = Image.fromarray((np.clip(br, 0, 1) * 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(radius * S / 4 + 1)).resize((W, H), Image.BILINEAR)
    return canvas + np.asarray(im).astype(np.float32) / 255 * strength

VIG = {}
def vignette(canvas, k=0.55):
    if k not in VIG:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        VIG[k] = (1 - k * np.clip(d - 0.45, 0, 1) ** 1.6)[..., None].astype(np.float32)
    return canvas * VIG[k]

GRAIN = None
def grain(canvas, f, amt=0.025):
    global GRAIN
    if GRAIN is None:
        rng = np.random.default_rng(9); GRAIN = rng.normal(0, 1, (4, H // 2, W // 2, 1)).astype(np.float32)
    g = GRAIN[f % 4].repeat(2, 0).repeat(2, 1)[:H, :W]
    return canvas + g * amt

def to_img(canvas):
    # soft tone-map then gamma-ish
    c = canvas / (1 + 0.15 * canvas)
    return Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8))

def overlay_glow(img, layer, glow=6, strength=1.0):
    """Composite RGBA PIL layer with a soft glow under it."""
    g = layer.filter(ImageFilter.GaussianBlur(P(glow)))
    if strength != 1.0:
        a = g.split()[3].point(lambda v: int(min(255, v * strength))); g.putalpha(a)
    img.paste(g, (0, 0), g); img.paste(layer, (0, 0), layer)

def text(d, xy, s, size, fill=WHITE, anchor="mm", kind="b", stroke=0):
    d.text(xy, s, font=F(size, kind), fill=fill, anchor=anchor, stroke_width=P(stroke), stroke_fill=(0, 0, 0, 200))

# ------------------------------------------------------------------ particles / streaks
def streak(d, x0, y0, x1, y1, col, width, head=None):
    n = 10
    for i in range(n):
        a = i / n; xa = lerp(x0, x1, a); ya = lerp(y0, y1, a); xb = lerp(x0, x1, a + 1 / n); yb = lerp(y0, y1, a + 1 / n)
        d.line((xa, ya, xb, yb), fill=col[:3] + (int(255 * a ** 1.5),), width=max(1, int(width * (0.3 + 0.7 * a))))
    if head: d.ellipse((x1 - head, y1 - head, x1 + head, y1 + head), fill=(255, 245, 220, 255))

# ------------------------------------------------------------------ silhouettes
def city(d, base, seed=3, collapse=0.0, lit=1.0, col=(12, 12, 20), t=0.0):
    rng = random.Random(seed); x = -P(20)
    while x < W + P(40):
        w = rng.randint(P(50), P(140)); h = rng.randint(P(120), P(420)) * (1 - collapse * rng.uniform(0.5, 0.95)); lean = collapse * rng.uniform(-P(25), P(25))
        d.polygon([(x, base), (x + w, base), (x + w + lean, base - h), (x + lean, base - h)], fill=col + (255,))
        for wy in range(int(base - h) + P(12), int(base) - P(8), P(18)):
            for wx in range(int(x) + P(8), int(x + w) - P(8), P(16)):
                if rng.random() < 0.35 * lit:
                    flick = 1 if collapse == 0 else (1 if rng.random() > collapse else 0)
                    if flick:
                        sx = wx + lean * (1 - (wy - base + h) / max(h, 1)); d.rectangle((sx, wy, sx + P(6), wy + P(8)), fill=(255, 200, 120, int(200 * lit)))
        x += w + rng.randint(0, P(12))

def station(d, cx, cy, scale=1.0, ang=0.0, glow=0.0):
    s = S * scale
    def R(px, py):
        ca, sa = math.cos(ang), math.sin(ang); return (cx + (px * ca - py * sa) * s, cy + (px * sa + py * ca) * s)
    d.polygon([R(-110, -4), R(110, -4), R(110, 4), R(-110, 4)], fill=(200, 200, 210, 255))
    for px in (-100, -70, 70, 100):
        d.polygon([R(px - 12, -60), R(px + 12, -60), R(px + 12, -8), R(px - 12, -8)], fill=(60, 80, 150, 255), outline=(150, 170, 220, 255))
        d.polygon([R(px - 12, 8), R(px + 12, 8), R(px + 12, 60), R(px - 12, 60)], fill=(60, 80, 150, 255), outline=(150, 170, 220, 255))
    d.polygon([R(-30, -14), R(30, -14), R(30, 14), R(-30, 14)], fill=(225, 225, 230, 255))
    d.polygon([R(-8, -40), R(8, -40), R(8, 40), R(-8, 40)], fill=(215, 215, 220, 255))
    if glow > 0:
        r = 60 * s * (0.6 + glow)
        d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 0.7), fill=(255, 140, 40, int(110 * glow)))

def lander(d, cx, base, scale=1.0, heat=0.0):
    s = S * scale; c = (int(160 + 95 * heat), int(150 - 40 * heat), int(140 - 90 * heat), 255)
    d.ellipse((cx - 90 * s, base - 40 * s, cx + 90 * s, base + 10 * s), fill=(90, 80, 70, 255))
    d.rectangle((cx - 55 * s, base - 120 * s, cx + 55 * s, base - 30 * s), fill=c)
    d.ellipse((cx - 70 * s, base - 170 * s, cx + 70 * s, base - 90 * s), fill=c)
    d.rectangle((cx - 8 * s, base - 230 * s, cx + 8 * s, base - 165 * s), fill=c)
    d.ellipse((cx - 40 * s, base - 260 * s, cx + 40 * s, base - 225 * s), fill=c)
    for k in (-1, 1): d.line((cx + k * 55 * s, base - 60 * s, cx + k * 120 * s, base - 20 * s), fill=c, width=max(1, int(6 * s)))

def blit_window(canvas, planet, sprite, cx, cy):
    """Place a windowed planet render whose centre is at canvas (cx, cy)."""
    wx0, wy0, ww, wh = planet.window
    x0 = int(cx + wx0); y0 = int(cy + wy0)
    cx0, cy0 = max(0, x0), max(0, y0); cx1, cy1 = min(W, x0 + ww), min(H, y0 + wh)
    if cx1 <= cx0 or cy1 <= cy0: return
    sp = sprite[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0]; a = sp[..., 3:4]
    canvas[cy0:cy1, cx0:cx1] = canvas[cy0:cy1, cx0:cx1] * (1 - a) + sp[..., :3]

class Limb:
    """Huge planet horizon rendered at reduced resolution then upscaled (smooth, fast)."""
    def __init__(self, name, R, horizon_y, width=None, depth=None, down=2, **kw):
        self.down = down; self.R = R; self.hy = horizon_y
        r = R // down; w = (width or W) // down + 4; dep = (depth or (H - horizon_y + P(40))) // down + 4
        top = kw.pop("top", P(220)) // down
        self.p = Planet(name, r, halo=kw.pop("halo", 0.05), window=(-w // 2, -r - top, w, top + dep), **kw)
    def draw(self, canvas, cx, rot=0.0, cloud_rot=None, light=(0.1, 0.7, 0.5), atmo_scale=1.0, night=1.0, dy=0):
        spr = self.p.render(rot=rot, cloud_rot=cloud_rot, light=light, atmo_scale=atmo_scale, night=night)
        im = Image.fromarray((np.clip(spr, 0, 1) * 255).astype(np.uint8), "RGBA")
        im = im.resize((spr.shape[1] * self.down, spr.shape[0] * self.down), Image.BICUBIC)
        spr = np.asarray(im).astype(np.float32) / 255
        wx0, wy0, ww, wh = self.p.window
        x0 = int(cx + wx0 * self.down); y0 = int(self.hy + dy + wy0 * self.down + self.R)
        x0c, y0c = max(0, x0), max(0, y0); x1c, y1c = min(W, x0 + spr.shape[1]), min(H, y0 + spr.shape[0])
        if x1c <= x0c or y1c <= y0c: return
        sp = spr[y0c - y0:y1c - y0, x0c - x0:x1c - x0]; a = sp[..., 3:4]
        canvas[y0c:y1c, x0c:x1c] = canvas[y0c:y1c, x0c:x1c] * (1 - a) + sp[..., :3]
