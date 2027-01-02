"""Turn a real, reusable clip of someone speaking into a finished Reel.
  python reel_make.py reels/FILE.json            render out/reels/FILE/ (reel.mp4 is not committed; preview.mp4, sheet.jpg and caption.txt are)
  python reel_make.py reels/FILE.json --publish  queue it in Buffer (needs "ok": true in the file and publish on)"""
import datetime as dt, hashlib, io, json, math, os, pathlib, re, subprocess, sys
from zoneinfo import ZoneInfo
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
import autopost as A, buf, guide, learn, look

W, H, FPS, Y0, CH, SR = 1080, 1920, 30, 375, 1230, 48000  # the clip melts into its own blurred light above and below: no bars
PRESS = re.compile(r"\b(C-?SPAN|MSNBC|CNN|NBC|CBS|ABC News|Fox|AP|Associated Press|AFP|Reuters|BBC|Getty|ESPN|NBA|Universal)\b", re.I)  # their licence tags are often wrong
NASA_OK = re.compile(r"^[A-Za-z0-9_.\- ]+$")


# ---------- the source video ----------
def source(ref):
    """'commons:123' or 'nasa:ID' -> dict(url, title, by, licence, page). Refuses anything we may not edit and reuse."""
    lib, _, i = ref.partition(":")
    if lib == "commons":
        p = A._get("https://commons.wikimedia.org/w/api.php", action="query", format="json", pageids=i, prop="videoinfo", viprop="url|size|extmetadata").json()["query"]["pages"][i]
        v = p["videoinfo"][0]; m = v["extmetadata"]; lic = A._plain(m, "LicenseShortName")
        if not A.OK_LICENCE.match(lic): raise A.Skip(f"licence {lic or 'missing'} does not allow this")
        if PRESS.search(A._plain(m, "Artist")): raise A.Skip("this belongs to a broadcaster or agency; look for the official recording of the same moment")
        return dict(url=v["url"], title=p["title"][5:], by=A._plain(m, "Artist")[:60] or "Unknown", licence=lic, page=f"commons.wikimedia.org/?curid={i}")
    if lib == "nasa" and NASA_OK.match(i):
        items = A._get(f"https://images-api.nasa.gov/asset/{i}").json()["collection"]["items"]
        mp4 = [x["href"] for x in items if x["href"].endswith(".mp4")]
        pick = next((x for k in ("~large", "~orig", "~medium", "~mobile") for x in mp4 if k in x), None)
        if not pick: raise A.Skip("NASA has no MP4 for this")
        return dict(url=pick.replace("http://", "https://"), title=i, by="NASA", licence="Public domain", page=f"images.nasa.gov/details/{i}")
    raise A.Skip("clip must be commons:ID or nasa:ID")


def fetch(ref):
    s = source(ref); f = pathlib.Path("/tmp") / (re.sub(r"\W", "_", ref) + pathlib.Path(s["url"].split("?")[0]).suffix)
    if not f.exists(): f.write_bytes(A._get(s["url"]).content)
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(f)], check=True, capture_output=True).stdout)["streams"][0]
    s.update(file=str(f), w=j["width"], h=j["height"]); return s


def content_box(f, w, h, cuts):
    """Many old tapes carry black bars inside the picture. Find the real picture: x, y, width, height."""
    top = np.zeros((h, w), np.uint8)
    for a, b in cuts:
        for t in np.linspace(a + .2, b - .3, 4):
            raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE).stdout
            if len(raw) == w * h: top = np.maximum(top, np.frombuffer(raw, np.uint8).reshape(h, w))
    ys = np.nonzero((top > 34).mean(1) > .08)[0]; xs = np.nonzero((top > 34).mean(0) > .08)[0]
    if len(ys) < h * .4 or len(xs) < w * .4: return 0, 0, w, h
    x, y, x2, y2 = xs[0], ys[0], xs[-1] + 1, ys[-1] + 1
    if (x2 - x) > w * .985 and (y2 - y) > h * .985: return 0, 0, w, h
    return int(x) + 4, int(y) + 4, int(x2 - x) - 8, int(y2 - y) - 8


def words(ref):
    """Transcript of a clip, made once and kept in out/speech/. `commons:ID@600-1800` transcribes only that part, in seconds."""
    ref, _, part = ref.partition("@"); d = A.ROOT / "out/speech"; d.mkdir(parents=True, exist_ok=True); stem = re.sub(r"\W", "_", ref)
    f = d / (stem + (f"@{part}" if part else "") + ".json")
    parts = [f] if part or f.exists() else sorted(d.glob(stem + "@*.json"))
    if not parts or not parts[0].exists():
        from faster_whisper import WhisperModel
        s = fetch(ref); a, b = part.split("-") if part else ("0", "99999")
        au = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", a, "-to", b, "-i", s["file"], "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout
        segs, _ = WhisperModel(os.environ.get("WHISPER", "small.en"), compute_type="int8", cpu_threads=4).transcribe(np.frombuffer(au, np.float32), word_timestamps=True, vad_filter=True, beam_size=1); a = float(a)
        rows = [dict(s=round(x.start + a, 2), e=round(x.end + a, 2), t=x.text.strip(), w=[[round(w.start + a, 2), round(w.end + a, 2), w.word.strip()] for w in x.words]) for x in segs]
        f.write_text(json.dumps(dict(title=s["title"], licence=s["licence"], size=f"{s['w']}x{s['h']}", rows=rows), ensure_ascii=False)); parts = [f]
    return sorted((r for q in parts for r in json.loads(q.read_text())["rows"]), key=lambda r: r["s"])


# ---------- lettering ----------
_foil = None
def text(t, size, gold=False, width=1000, edge=0):
    global _foil
    _foil = _foil or look.foil(1200, 700, A._rgb(A.CFG["accent"]), A._rgb(A.CFG["accent_dark"]))
    f = ImageFont.truetype(A.FONT, size)
    while max(f.getlength(x) for x in t.split("\n")) > width: size -= 4; f = ImageFont.truetype(A.FONT, size)
    ls = t.split("\n"); lh = int(size * .95); w = int(max(f.getlength(x) for x in ls)) + 90; h = lh * len(ls) + 90; m = Image.new("L", (w, h)); d = ImageDraw.Draw(m)
    for n, x in enumerate(ls): d.text((w / 2, 40 + n * lh), x, font=f, fill=255, anchor="ma")
    a = np.asarray(m).astype(np.float32) / 255; rim = 0
    if edge:  # black outline, so captions read on any background
        rim = cv2.GaussianBlur(cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * edge + 1,) * 2)), (0, 0), 1)
    sh = np.maximum(rim, np.clip(cv2.GaussianBlur(a, (0, 0), 12) * 1.7, 0, .9))
    c = look.f32(_foil.crop((0, 0, w, h))) if gold else np.ones((h, w, 3), np.float32)
    return np.dstack([c * a[..., None], a + sh * (1 - a)]).astype(np.float32)


def put(im, la, cx, cy, k=1.):
    h, w = la.shape[:2]; x, y = int(cx - w / 2), int(cy - h / 2); x0, y0 = max(0, x), max(0, y); x1, y1 = min(im.shape[1], x + w), min(im.shape[0], y + h)
    q = la[y0 - y:y1 - y, x0 - x:x1 - x]; r = im[y0:y1, x0:x1].astype(np.float32)
    im[y0:y1, x0:x1] = np.clip(r * (1 - q[..., 3:] * k) + q[..., :3] * 255 * k, 0, 255).astype(np.uint8)


def groups(ws):
    """Short caption lines that follow the voice."""
    out, cur = [], []
    for n, (s, e, t) in enumerate(ws):
        line = " ".join(x[2] for x in cur); last = line[-1:]
        if cur and (s - cur[-1][1] > .7 or len(line + t) > (30 if t[-1:] in ".?!" and len(t) <= 8 else 23) or len(cur) >= (7 if t[-1:] in ".?!" and len(t) <= 8 else 6) or last in ".?!" or (last in ",;:" and len(cur) >= 3)): out.append(cur); cur = []
        cur.append((s, e, t))
    if cur: out.append(cur)
    g = [[c[0][0], c[-1][1], " ".join(x[2] for x in c)] for c in out]
    for a, b in zip(g, g[1:]): a[1] = min(b[0], a[1] + .6)
    return g


# ---------- the Reel ----------
def check(p):
    bad = guide.reel_problems(p)
    if bad: raise A.Skip("guide: " + "; ".join(bad))


def spoken(p, rows):
    """The words inside the cuts, corrected and moved to the Reel's own clock."""
    fix = {k.lower(): v for k, v in p.get("fix", {}).items()}; out, t0 = [], 0.
    for a, b in p["cut"]:
        for ws, we, t in rows:
            if ws >= a - .08 and we <= b + .2:
                if len(t) > 1 and t[0] in ",-" and out: out[-1] = (out[-1][0], t0 + we - a, out[-1][2] + t); continue  # "9" ",000" and "50" "-50"
                core = t.strip(".,?!;:"); tail = t[len(t.rstrip(".,?!;:")):]; new = fix.get(core.lower(), core)
                if new: out.append((t0 + max(0, ws - a), t0 + we - a, new + tail))
        t0 += round((b - a) * FPS) / FPS
    return out


def lines(a, b):
    """Two lettering lines for the top of the picture, as one layer the size of that area."""
    im = np.zeros((330, W, 4), np.float32)
    for t, size, gold, cy in ((a, 138, False, 88), (b, 158, True, 214)):
        if not t: continue
        la = text(t.upper(), size, gold, 980, 5); h, w = la.shape[:2]; y, x = int(cy - h / 2), (W - w) // 2; y0 = max(0, y); y1 = min(330, y + h)
        q = la[y0 - y:y1 - y]; z = im[y0:y1, x:x + w]; im[y0:y1, x:x + w] = q + z * (1 - q[..., 3:])
    return im


def foot(p):
    """The logo, and the follow line that replaces it at the end."""
    lg = Image.open(A.ROOT / "logo.png").convert("RGBA"); lg = lg.resize((320, round(320 * lg.height / lg.width)), Image.LANCZOS); l = np.asarray(lg).astype(np.float32) / 255
    c = A.CFG["closers"]; line = c[int(hashlib.md5((p["date"] + p["slot"]).encode()).hexdigest(), 16) % len(c)].upper()
    return np.dstack([l[..., :3] * l[..., 3:], l[..., 3]]), text("FOLLOW US NOW", 124, True, edge=5), text(line.replace("FOLLOW US NOW", "").strip(), 62, edge=3)


def render(p, out):
    out.mkdir(parents=True, exist_ok=True); s = fetch(p["clip"]); sw, sh = s["w"], s["h"]
    bx, by, cw_, ch_ = p.get("box") or content_box(s["file"], sw, sh, p["cut"]); full = sw, sh  # "box": [x, y, width, height] keeps only the footage inside a designed frame
    if bx < 0 or by < 0 or bx + cw_ > sw or by + ch_ > sh: raise A.Skip("box is outside the picture")
    sw, sh = cw_, ch_
    if sh < 460: raise A.Skip(f"clip is only {sw}x{sh}, needs 480 lines or more")
    rows = [w for r in words(p["clip"]) for w in r["w"]]; caps = groups(spoken(p, rows)); gold = {x.lower() for x in p.get("gold", [])}
    if len(caps) < 4: raise A.Skip("almost nobody speaks in these cuts")
    art = [(a, b, text(t.upper(), 116, any(g in t.lower() for g in gold), 960, 6)) for a, b, t in caps]
    logo, fol, fol2 = foot(p); hold = round(min(2, p.get("hold", 0)) * FPS); total = sum(round((b - a) * FPS) for a, b in p["cut"]) + hold;  # "hold": seconds (up to 2) to keep the last frame, when the source fades out right after the last word
    cw0 = min(sw, sh * W / CH); done = 0; audio = []
    story = [(0., lines(*p["head"]))] + [(float(x["t"]), lines(*(x["text"] + [""])[:2])) for x in p["story"]]
    g = np.ones(CH, np.float32); g[:130] = np.linspace(0, 1, 130) ** 1.5; g[-200:] = np.linspace(1, 0, 200) ** 1.3; g = g[:, None, None]
    yy = np.arange(H, dtype=np.float32); dark = (.17 + .43 * np.clip((yy - 330) / 200, 0, 1) - .22 * np.clip((yy - 1450) / 250, 0, 1))[:, None, None]
    low = 1 - .45 * np.clip((np.arange(CH, dtype=np.float32) - 780) / 300, 0, 1)[:, None, None]
    enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-maxrate", "12M", "-bufsize", "20M", "-pix_fmt", "yuv420p", "-g", "60", str(out / "silent.mp4")], stdin=subprocess.PIPE)
    for n, (a, b) in enumerate(p["cut"]):
        M = round((b - a) * FPS); N = M + (hold if n == len(p["cut"]) - 1 else 0); fx = p.get("focus"); fx = fx[n] if isinstance(fx, list) else fx; prev = cx = im = None
        raw = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-ss", str(a), "-i", s["file"], "-an", "-vf", f"fps={FPS}", "-frames:v", str(M), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        for f in range(N):
            raw_ = raw.stdout.read(full[0] * full[1] * 3) if f < M else b""
            if len(raw_) == full[0] * full[1] * 3: im = np.ascontiguousarray(np.frombuffer(raw_, np.uint8).reshape(full[1], full[0], 3)[by:by + sh, bx:bx + sw])
            elif f < M - 15: raise A.Skip("the clip ends before this cut does")
            tiny = cv2.resize(im, (64, 36)).astype(np.float32)
            if prev is None or np.abs(tiny - prev).mean() > 28:  # a new camera shot: put the main face in the middle
                box = A.face_box(Image.fromarray(im)) if fx is None else None
                cx = fx if fx is not None else (box[0] + box[2] / 2) / sw if box is not None else .5
                sf = p.get("shift", 0); cx += (sf[n] if isinstance(sf, list) else sf) * cw0 / sw
            prev = tiny
            z = (1.0 if n % 2 == 0 else 1.12) * (1 + .04 * f / N); w = cw0 / z; h = w * CH / W  # a small push-in; a closer view after each cut
            x0 = min(max(0, cx * sw - w / 2), sw - w); y0 = min(max(0, (sh - h) * p.get("up", .3)), max(0, sh - h))
            pic = cv2.warpAffine(im, np.float32([[W / w, 0, -x0 * W / w], [0, W / w, -y0 * W / w]]), (W, CH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            pic = cv2.addWeighted(pic, 1.25, cv2.GaussianBlur(pic, (0, 0), 1.6), -.25, 0)
            if n and f < 4: pic = cv2.addWeighted(pic, .55 + f * .11, np.full_like(pic, 255), .45 - f * .11, 0)
            t = done / FPS; fr = cv2.resize(cv2.GaussianBlur(cv2.resize(pic, (54, 96), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H), interpolation=cv2.INTER_CUBIC) * dark
            fr[Y0:Y0 + CH] = fr[Y0:Y0 + CH] * (1 - g) + pic * low * g; fr = np.clip(fr, 0, 255).astype(np.uint8)
            k = max(i for i, x in enumerate(story) if x[0] <= t); put(fr, story[k][1], W / 2, 175 + 165, min(1, .4 + (t - story[k][0]) * 5) if k else 1)
            if done > total - 3.2 * FPS: put(fr, fol, W / 2, 1490); put(fr, fol2, W / 2, 1585)
            else: put(fr, logo, W / 2, 1530)
            for ca, cb, la in art:
                if ca <= t < cb: put(fr, la, W / 2, 1335, min(1, .55 + (t - ca) * 6))
            enc.stdin.write(fr.tobytes()); done += 1
        raw.stdout.close(); raw.wait()
        au = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(a), "-i", s["file"], "-t", str(M / FPS + (0 if N > M else .1)), "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout, np.float32).reshape(-1, 2)
        k = N * SR // FPS; au = np.pad(au[:k], ((0, max(0, k - len(au))), (0, 0))).copy(); m = int(.04 * SR); au[:m] *= np.linspace(0, 1, m)[:, None]; au[-m:] *= np.linspace(1, 0, m)[:, None]; audio.append(au)
    enc.stdin.close()
    if enc.wait(): raise RuntimeError("video encoder failed")
    au = np.concatenate(audio); m = SR; au[-m:] *= np.linspace(1, 0, m)[:, None]
    if np.sqrt((au ** 2).mean()) < 1e-3: raise A.Skip("the clip has no sound")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "silent.mp4"), "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", "highpass=f=70,afftdn=nr=8:nf=-45,loudnorm=I=-14:TP=-1.5:LRA=9", "-ar", str(SR), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out / "reel.mp4")], input=au.astype(np.float32).tobytes(), check=True)
    (out / "silent.mp4").unlink()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "reel.mp4"), "-vf", "scale=540:-2", "-c:v", "libx264", "-crf", "26", "-preset", "fast", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(out / "preview.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "reel.mp4"), "-vf", f"fps=20/{total / FPS},scale=300:-1,tile=10x2", "-frames:v", "1", str(out / "sheet.jpg")], check=True)
    tags = " ".join("#" + h.lstrip("#") for h in p["hashtags"])
    (out / "caption.txt").write_text(f"{p['caption'].strip()}\n\nVideo: {s['by']}, {s['licence']}, {s['page']} (cut and captioned)\n\n{tags}")
    return dict(ok=True, seconds=round(total / FPS, 1), source=f"{sw}x{sh}", captions=[c[2] for c in caps])


def clash(p, me):
    """The same moment is never posted twice."""
    for f in (A.ROOT / "reels").glob("*.json"):
        if f.name == me: continue
        q = json.loads(f.read_text())
        if q.get("clip") == p["clip"] and any(a < d and c < b for a, b in p["cut"] for c, d in q.get("cut", [])): return f.name


def main():
    src = pathlib.Path(sys.argv[1]); p = json.loads(src.read_text()); out = A.ROOT / "out/reels" / src.stem; log = out / "result.json"
    if "--publish" not in sys.argv:
        try:
            bad = guide.reel_problems(p); twin = clash(p, src.name)
            if bad or twin: raise A.Skip("; ".join(bad) or f"already used in {twin}")
            r = render(p, out)
        except (A.Skip, A.requests.RequestException) as e: r = dict(ok=False, why=str(e))
        out.mkdir(parents=True, exist_ok=True); log.write_text(json.dumps(r, indent=1, ensure_ascii=False)); print("REEL", src.stem, json.dumps(r, ensure_ascii=False)[:1500]); return
    r = json.loads(log.read_text())
    if not r["ok"] or r.get("buffer_id"): return print("REEL not queued:", r.get("why") or "already in Buffer")
    if not p.get("ok") or not A.CFG["publish"]: return print("REEL preview only: add \"ok\": true after looking at it" if A.CFG["publish"] else "REEL publishing is off")
    due = dt.datetime.fromisoformat(f"{p['date']}T{p['slot']}").replace(tzinfo=ZoneInfo(A.CFG["timezone"])); now = dt.datetime.now(dt.timezone.utc)
    if now - due > dt.timedelta(hours=1, minutes=45): return print("REEL too late for this slot")
    due = max(due, (now + dt.timedelta(minutes=6)).astimezone(due.tzinfo))
    seen = A.ROOT / "out/stats.json"; trial = learn.trial(dt.date.fromisoformat(p["date"]), p["slot"], json.loads(seen.read_text()) if seen.exists() else [])
    q = buf.create(os.environ.get("BUFFER_CHANNEL_ID") or A.CFG["buffer_channel_id"], "reel", [out / "reel.mp4"], (out / "caption.txt").read_text(), due, cover_ms=int(p.get("cover", 1.0) * 1000), trial=trial)
    r.update(buffer_id=q["id"], due=due.isoformat(), **({"trial": True} if q["trial"] else {})); log.write_text(json.dumps(r, indent=1, ensure_ascii=False)); print("REEL queued", q["id"], f"{due:%d %b %H:%M}")


if __name__ == "__main__":
    main()
