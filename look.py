"""The page's look: sharp, high-contrast, dramatic pictures.

Faces are never redrawn, reshaped or generated. Only light, colour, sharpness and backgrounds
change, and pictures of different scenes are always kept apart by visible dividers.
"""
import random
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter

W = 1080
MOODS = {  # background tint, light colour
    "fire": ((38, 14, 10), (255, 122, 30)), "ice": ((8, 20, 44), (70, 165, 255)),
    "gold": ((34, 24, 6), (255, 196, 40)), "red": ((40, 6, 10), (255, 52, 44)),
    "teal": ((4, 30, 34), (40, 220, 205)), "violet": ((26, 8, 44), (178, 92, 255))}
ORDER = ["fire", "ice", "gold", "red", "teal", "violet"]
_session = None


def f32(im): return np.asarray(im.convert("RGB")).astype(np.float32) / 255
def pil(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
def col(c): return np.array(c, np.float32) / 255


def cutout(img, model="birefnet-portrait"):
    """Soft mask of the person, 0 to 1."""
    global _session
    from rembg import new_session, remove
    if _session is None: _session = new_session(model)
    small = img.copy(); small.thumbnail((1600, 1600))
    m = remove(small, session=_session, only_mask=True).convert("L").resize(img.size, Image.LANCZOS)
    a = np.asarray(m).astype(np.float32) / 255
    return np.clip((a - .06) / .88, 0, 1)


def clarity(a, amount=.55, fine=.5):
    """Local contrast plus fine sharpening."""
    wide = cv2.GaussianBlur(a, (0, 0), 22); a = a + (a - wide) * amount * .45
    near = cv2.GaussianBlur(a, (0, 0), 1.3); return np.clip(a + (a - near) * fine, 0, 1)


def contrast(a, k): return np.clip(a + k * (a - .5) * 4 * a * (1 - a), 0, 1)


def saturate(a, k):
    g = a @ np.array([.299, .587, .114], np.float32); return np.clip(g[..., None] + (a - g[..., None]) * k, 0, 1)


def vignette(a, s=.55):
    h, w = a.shape[:2]; y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot((x - w / 2) / (w * .72), (y - h * .45) / (h * .8)); return a * (1 - s * np.clip(r - .35, 0, 1))[..., None]


def screen(a, b): return 1 - (1 - a) * (1 - b)


def glow(h, w, cx, cy, r, c, k):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot(x - cx, y - cy) / r
    return np.exp(-d * d * 1.6)[..., None] * col(c) * k


def embers(h, w, c, seed, n=130):
    rnd = random.Random(seed); im = Image.new("RGB", (w, h)); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = rnd.uniform(0, w), h * rnd.random() ** .7; s = rnd.choice([1, 1, 1.5, 2, 3]); k = rnd.uniform(.35, 1)
        q = tuple(int(min(255, v * k + 40 * k)) for v in c); dx, dy = rnd.uniform(-5, 5), rnd.uniform(-9, -2)
        d.line((x, y, x + dx * s, y + dy * s), fill=q, width=max(1, round(s * 1.4)))
    a = f32(im); return np.clip(a + cv2.GaussianBlur(a, (0, 0), 7) * 1.6, 0, 1)


def scene(img, mood=None):
    """A place or object: richer colour, deeper shadows, crisp detail."""
    a = f32(img); tint, light = MOODS.get(mood, (None, None))
    a = saturate(contrast(clarity(a, .7, .55), .55), 1.28)
    if tint is not None:
        lum = (a @ np.array([.299, .587, .114], np.float32))[..., None]
        a = a * (.42 + .62 * col(light)) + col(tint) * (1 - lum) * .22
    o = f32(img); y = (o @ np.array([.299, .587, .114], np.float32))[..., None]; keep = np.clip((cv2.GaussianBlur(y, (0, 0), 3)[..., None] - .55) / .3, 0, 1)
    a = a * (1 - keep) + np.clip(o * .9, 0, 1) * keep  # fireworks, snow and bright skies keep their detail
    return pil(vignette(a, .6))


def natural(a):
    """Crisper light on a person. Works on brightness only, so skin keeps its own colour and tone."""
    y = (a @ np.array([.299, .587, .114], np.float32))[..., None]
    wide, near = cv2.GaussianBlur(y, (0, 0), 24)[..., None], cv2.GaussianBlur(y, (0, 0), 1.2)[..., None]
    y2 = np.clip(y + (y - wide) * .10 + (y - near) * .55, .001, 1); y2 = y2 + .10 * (y2 - .5) * 4 * y2 * (1 - y2)
    y2 *= y.mean() / y2.mean()
    return np.clip(a * (y2 / np.maximum(y, .02)), 0, 1)


def lit(crop, m, mood):
    """The person's own pixels, crisper, with coloured light on the outline only."""
    inner = np.clip(m - cv2.GaussianBlur(m, (0, 0), 7), 0, 1) * (m > .7)
    from pymatting import estimate_foreground_ml
    own = estimate_foreground_ml(np.asarray(crop).astype(np.float64) / 255, m.astype(np.float64)).astype(np.float32)
    return screen(natural(np.clip(own, 0, 1)), (inner * .9)[..., None] * col(MOODS[mood][1]))


def smoke(h, w, seed):
    rng = np.random.default_rng(seed); a = np.zeros((h, w), np.float32)
    for k, o in enumerate((3, 6, 12, 24, 48)):
        a += cv2.resize(rng.random((o + 1, o + 1), dtype=np.float32), (w, h), interpolation=cv2.INTER_CUBIC) / 2 ** k
    a = (a - a.min()) / (a.max() - a.min()); return np.clip((a - .38) * 1.9, 0, 1)[..., None]


def portrait(crop, m, mood, seed, hidden=False):
    """One person on a dark, glowing backdrop."""
    h, w = m.shape; tint, light = MOODS[mood]
    ys, xs = np.nonzero(m > .5); cx, top = (xs.mean(), ys.min()) if len(xs) else (w / 2, h * .2)
    bg = np.ones((h, w, 3), np.float32) * col(tint) * .8
    bg = screen(bg, glow(h, w, cx, top + h * .34, w * .5, light, .62) * (.45 + .75 * smoke(h, w, seed)))
    other = MOODS["ice" if mood in ("fire", "red", "gold") else "fire"][1]
    bg = screen(bg, glow(h, w, w * 1.02, h * .2, w * .42, other, .34) * smoke(h, w, seed + 1))
    bg = screen(vignette(bg, .95), embers(h, w, light, seed))
    who = lit(crop, m, mood)
    if hidden:  # a mystery slide: only the outline shows, and the next slide reveals the person
        rim = np.clip(m - cv2.GaussianBlur(m, (0, 0), 5), 0, 1) * (m > .6)
        who = np.ones_like(who) * col(tint) * .10 + (rim * 1.7)[..., None] * col(light)
        bg = screen(bg, glow(h, w, cx, top + h * .3, w * .46, light, .55))
    return pil(bg * (1 - m[..., None]) + who * m[..., None])


def grain(im, seed, k=.020):
    """Fine film grain, a little stronger in the midtones."""
    a = f32(im); n = np.random.default_rng(seed).normal(0, k, a.shape[:2]).astype(np.float32)
    y = a.mean(2); return pil(a + (n * (.35 + 2.6 * y * (1 - y)))[..., None])


def foil(w, h, bright, deep, seed=5):
    """Brushed gold leaf for the headlines."""
    rng = np.random.default_rng(seed); s = int(np.hypot(w, h)) + 8; a = np.zeros((s, s), np.float32)
    for sx, sy, k in ((90, 1.1, 1.0), (34, .8, .8), (160, 7, 1.3), (60, 60, 1.1)):
        n = cv2.GaussianBlur(rng.normal(0, 1, (s, s)).astype(np.float32), (0, 0), sigmaX=sx, sigmaY=sy); a += k * n / n.std()
    a = cv2.warpAffine(a, cv2.getRotationMatrix2D((s / 2, s / 2), 24, 1), (s, s), borderMode=cv2.BORDER_REFLECT)
    y, x = (s - h) // 2, (s - w) // 2; a = a[y:y + h, x:x + w]; t = np.clip(.62 + .20 * a / a.std(), 0, 1)[..., None]
    c = col(deep) * (1 - t) + col(bright) * t; return pil(c + np.clip(t - .88, 0, 1) * col((255, 244, 170)) * 1.4)


def worlds(panels, moods, h):
    """Up to four scenes side by side, split by slanted gold lines."""
    n = len(panels); s = 2; lean = 70 * s; big = Image.new("RGB", (W * s, h * s)); step = W * s / n; lines = []
    for i, (im, mood) in enumerate(zip(panels, moods)):
        x0, x1 = i * step, (i + 1) * step
        quad = [(x0 + lean if i else 0, 0), (x1 + lean if i < n - 1 else W * s, 0),
                (x1 - lean if i < n - 1 else W * s, h * s), (x0 - lean if i else 0, h * s)]
        l = int(min(q[0] for q in quad)); r = int(max(q[0] for q in quad))
        k = max((r - l) / im.width, h * s / im.height); t = im.resize((round(im.width * k) + 1, round(im.height * k) + 1), Image.LANCZOS)
        ox, oy = (t.width - (r - l)) // 2, int((t.height - h * s) * .4); t = t.crop((ox, oy, ox + r - l, oy + h * s)); t = scene(t, mood) if mood else t
        mk = Image.new("L", (r - l, h * s)); ImageDraw.Draw(mk).polygon([(x - l, y) for x, y in quad], fill=255)
        big.paste(t, (l, 0), mk)
        if i: lines.append((quad[0], quad[3]))
    g = Image.new("RGB", big.size); d = ImageDraw.Draw(g)
    for a, b in lines: d.line((a, b), fill=(255, 205, 50), width=5 * s)
    big = big.resize((W, h), Image.LANCZOS); g = f32(g.resize((W, h), Image.LANCZOS))
    return pil(screen(screen(f32(big) * .92, cv2.GaussianBlur(g, (0, 0), 9) * 1.2), g))


def hero(back, person, m, mood):
    """The person large in front of the panels, with a gold outline so it reads as a collage."""
    b = f32(back); near = cv2.GaussianBlur(m, (0, 0), 46)[..., None]; b = b * (1 - .45 * near)
    solid = cv2.GaussianBlur(cv2.morphologyEx((m > .5).astype(np.float32), cv2.MORPH_OPEN, np.ones((31, 31), np.float32)), (0, 0), 9)
    halo = np.clip(cv2.GaussianBlur(solid, (0, 0), 26) * 1.25, 0, 1); b = screen(b, halo[..., None] * col((255, 160, 30)) * .85)
    return pil(b * (1 - m[..., None]) + lit(person, m, mood) * m[..., None])


def strips(faces, h):
    """Several people in equal panels with clean white dividers."""
    n = len(faces); g = 6; w = (W - g * (n - 1)) // n; out = Image.new("RGB", (W, h), "white")
    for i, im in enumerate(faces):
        out.paste(pil(natural(f32(im))), (i * (w + g), 0))
    return out


def circle(slide, im, cx, cy, r):
    s = 3; mk = Image.new("L", (2 * r * s,) * 2); ImageDraw.Draw(mk).ellipse((0, 0, 2 * r * s - 1, 2 * r * s - 1), fill=255)
    mk = mk.resize((2 * r, 2 * r), Image.LANCZOS); ring = mk.resize((2 * r + 12, 2 * r + 12))
    slide.paste((255, 204, 50), (cx - r - 6, cy - r - 6), ring); slide.paste(im.resize((2 * r, 2 * r), Image.LANCZOS), (cx - r, cy - r), mk)
