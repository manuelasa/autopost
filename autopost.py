"""Turns a day's story file into finished carousels and queues them in Buffer.

  python autopost.py posts/2026-12-28.json          render, and publish if config says so
  python autopost.py posts/2026-12-28.json --dry    render only

Celebrity photos come from Wikimedia Commons. Only licences that allow commercial
use and editing are accepted, and the credit is written into the caption and slide.
"""
import argparse, datetime as dt, html, io, json, os, pathlib, re, sys, time
from zoneinfo import ZoneInfo
import cv2, numpy as np, requests
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = pathlib.Path(__file__).parent
CFG = json.loads((ROOT / "config.json").read_text())
FONT = str(ROOT / "fonts/BebasNeue.ttf")
W, H = 1080, 1440
OK_LICENCE = re.compile(r"^(CC BY(-SA)? \d|CC0|Public domain)", re.I)
BAD_TITLE = re.compile(r"\b(wax|tussaud|statue|sculpture|cosplay|drawing|painting|mural|graffiti|signature|"
                       r"autograph|poster|logo|cartoon|caricature|fan ?art|ai[- ]generated|grave|funeral|"
                       r"cremation|star on|walk of fame star|screenshot)\b", re.I)
USED = ROOT / "used_photos.json"


class Skip(Exception):
    """This post can't be made safely; skip it and carry on with the others."""


# ---------- photos ----------
def _get(url, **params):
    ua = {"User-Agent": f"CarouselBot/1.0 ({CFG['contact']})"}
    for i in range(4):
        r = requests.get(url, params=params or None, headers=ua, timeout=60)
        if r.status_code in (429, 503):
            time.sleep(5 * (i + 1)); continue
        r.raise_for_status()
        return r
    raise Skip(f"photo library is busy: {url}")


def _plain(meta, key):
    v = html.unescape(re.sub(r"<[^>]+>", " ", str(meta.get(key, {}).get("value", ""))))
    return re.sub(r"\s+", " ", v).strip()


def _search(q, width=1200, tries=3):
    """The search sometimes answers with nothing by mistake, so an empty answer is asked again."""
    for i in range(tries):
        pages = [p for p in _search_once(q, width) if p.get("imageinfo")]
        if pages or i == tries - 1: return pages
        time.sleep(4 * (i + 1))


def _search_once(q, width):
    j = _get("https://commons.wikimedia.org/w/api.php", format="json", action="query",
             generator="search", gsrnamespace=6, gsrlimit=50,
             gsrsearch=f"{q} filetype:bitmap filew:>{width}", prop="imageinfo", iiprop="size|url|extmetadata",
             iiurlwidth=1920).json()
    return list(j.get("query", {}).get("pages", {}).values())


def candidates(name, person):
    """Photos whose title names the subject and whose licence allows this use, best first."""
    pages = _search(f'intitle:"{name}"')
    if person:
        hit = _get("https://www.wikidata.org/w/api.php", format="json", action="wbsearchentities",
                   language="en", limit=1, search=name).json().get("search")
        if hit:
            pages += _search(f"haswbstatement:P180={hit[0]['id']}")
    out, seen, last = [], set(), re.sub(r",? (Jr|Sr)\.?$", "", name).split()[-1].lower()
    for p in pages:
        if p["pageid"] in seen:
            continue
        seen.add(p["pageid"])
        info, title = p["imageinfo"][0], p["title"][5:]
        m = info.get("extmetadata", {})
        lic, artist = _plain(m, "LicenseShortName"), _plain(m, "Artist")
        free = re.match(r"CC0|Public domain", lic, re.I)
        # Tags on Commons are sometimes wrong, so the file title must name the subject too.
        if not OK_LICENCE.match(lic) or BAD_TITLE.search(title) or last not in title.lower():
            continue
        if not free and (not artist or not _plain(m, "LicenseUrl")):
            continue
        yr = re.search(r"(19|20)\d\d", _plain(m, "DateTimeOriginal"))
        yr = int(yr.group()) if yr else 2000
        score = yr + (4 if info["height"] >= info["width"] else 0) - (3 if re.search(r" (and|&|with) ", title) else 0)
        out.append((score, dict(id=p["pageid"], title=title, url=info.get("thumburl") or info["url"],
                                artist=artist[:60] or "Unknown", licence=lic, licence_url=_plain(m, "LicenseUrl"),
                                page=f"commons.wikimedia.org/?curid={p['pageid']}")))
    return [c for _, c in sorted(out, key=lambda x: -x[0])]


_CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def face_box(img):
    small = img.convert("L"); k = 700 / max(small.size)
    small = small.resize((int(small.width * k), int(small.height * k)))
    f = _CASCADE.detectMultiScale(np.array(small), 1.1, 7, minSize=(45, 45))
    return [int(v / k) for v in max(f, key=lambda b: b[2] * b[3])] if len(f) else None


def commons_photo(name, person, used, taken):
    today = dt.date.today()
    for c in candidates(name, person)[:12]:
        last = used.get(str(c["id"]))
        if c["id"] in taken or (last and (today - dt.date.fromisoformat(last)).days < CFG["photo_repeat_days"]):
            continue
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(_get(c["url"]).content))).convert("RGB")
        box = face_box(img) if person else None
        if person and not box:
            continue
        taken.add(c["id"]); used[str(c["id"])] = today.isoformat()
        return img, box, c
    raise Skip(f"no suitable licensed photo of {name}")


def credit(c):
    lic = c["licence"]
    if re.match(r"CC0|Public domain", lic, re.I):
        return f"{c['artist']}, {lic}, {c['page']}"
    return f"{c['artist']}, {lic} ({re.sub('^https?://', '', c['licence_url']).rstrip('/')}), {c['page']}, cropped and text added"


# ---------- slides ----------
def _rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def fit(img, box, w, h):
    k = max(w / img.width, h / img.height)
    img = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    cx, cy = img.width / 2, img.height * .42
    if box:
        cx, cy = (box[0] + box[2] / 2) * k, (box[1] + box[3] / 2) * k + h * .08
    x = min(max(cx - w / 2, 0), img.width - w); y = min(max(cy - h / 2, 0), img.height - h)
    return img.crop((int(x), int(y), int(x) + w, int(y) + h))


def wrap(text, size, width):
    """Fewest lines that fit, then as evenly filled as possible."""
    f = ImageFont.truetype(FONT, size); words = text.split(); best = None
    def go(i, lines):
        nonlocal best
        if i == len(words):
            ws = [f.getlength(l) for l in lines]; key = (len(lines), max(ws) - min(ws))
            if best is None or key < best[0]: best = (key, lines)
            return
        if len(lines) >= 4: return
        for j in range(i + 1, len(words) + 1):
            l = " ".join(words[i:j])
            if f.getlength(l) > width: break
            go(j, lines + [l])
    go(0, [])
    return best and best[1]


def render(text, img, box, cover=False, note=""):
    text = text.upper(); top_max, max_lines = (208, 3) if cover else (125, 3)
    size = top_max
    while size > 70:
        lines = wrap(text, size, W - 56)
        if lines and len(lines) <= max_lines: break
        size -= 4
    else:
        raise Skip(f"headline too long: {text}")
    step = int(size * .82); block = step * len(lines); y0 = H - 82 - block
    slide = Image.new("RGB", (W, H), "black"); photo_h = min(H, y0 + 150)
    slide.paste(fit(img, box, W, photo_h), (0, 0))
    a = np.asarray(slide).astype(np.float32); start, end = y0 - 230, y0 + 10
    ramp = 1 - np.clip((np.arange(H) - start) / (end - start), 0, 1) ** 1.3
    slide = Image.fromarray((a * ramp[:, None, None]).astype(np.uint8))
    c1, c2 = np.array(_rgb(CFG["accent"])), np.array(_rgb(CFG["accent_dark"]))
    t = (np.sin(np.add.outer(np.arange(H) * .021, np.arange(W) * .009)) + 1)[..., None] / 2
    fill = Image.fromarray((c1 * t + c2 * (1 - t)).astype(np.uint8))
    mask = Image.new("L", (W, H)); d = ImageDraw.Draw(mask); f = ImageFont.truetype(FONT, size)
    for i, l in enumerate(lines):
        d.text((W / 2, y0 + i * step + step), l, font=f, fill=255, anchor="ms")
    slide.paste(fill, (0, 0), mask); d = ImageDraw.Draw(slide)
    if cover:
        y = y0 - 34; logo = ROOT / "logo.png"
        if logo.exists():
            im = Image.open(logo).convert("RGBA"); im = im.crop(im.getbbox())
            im = im.resize((300, round(300 * im.height / im.width)), Image.LANCZOS)
            slide.paste(im, (int(W / 2 - 150), int(y - im.height * .6)), im); half = 172
        else:
            b = ImageFont.truetype(FONT, 34); half = b.getlength(CFG["page_name"]) / 2 + 22
            d.text((W / 2, y), CFG["page_name"], font=b, fill="white", anchor="mm")
        d.line((86, y, W / 2 - half, y), fill=_rgb(CFG["accent"]), width=3)
        d.line((W / 2 + half, y, W - 86, y), fill=_rgb(CFG["accent"]), width=3)
    if note:
        d.text((W - 24, 22), note, font=ImageFont.truetype(FONT, 22), fill="white", anchor="ra",
               stroke_width=2, stroke_fill="black")
    return slide


# ---------- posts ----------
def check(p):
    s = p["slides"]
    if not 2 <= len(s) <= 10: raise Skip("needs 2 to 10 slides")
    if len(p.get("sources", [])) < 2: raise Skip("needs two sources")
    if len(p.get("hashtags", [])) > 5: raise Skip("more than five hashtags")
    if p.get("sponsored") and any("person" in x["photo"] for x in s):
        raise Skip("sponsored posts can't show celebrity photos")


def build(p, out, used):
    check(p); out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.*"): old.unlink()
    credits, taken, files, ai = [], set(), [], False
    for i, s in enumerate(p["slides"]):
        ph = s["photo"]; box, note = None, ""
        if "file" in ph:
            img = Image.open(ROOT / ph["file"]).convert("RGB"); ai |= bool(ph.get("ai"))
        else:
            person = "person" in ph
            try:
                img, box, c = commons_photo(ph["person" if person else "thing"], person, used, taken)
            except Skip:
                if "backup" not in ph: raise
                img, box, c = commons_photo(ph["backup"], False, used, taken)
            credits.append((i + 1, credit(c))); note = f"Photo: {c['artist'][:40]} / {c['licence']}"
        f = out / f"{i + 1:02d}.jpg"
        render(s["text"], img, box, i == 0, note).save(f, quality=93); files.append(f)
    cap = p["caption"].strip()
    if credits:
        cap += "\n\nPhotos via Wikimedia Commons:\n" + "\n".join(f"{n}. {c}" for n, c in credits)
        if any("BY-SA" in c for _, c in credits):
            cap += "\nSlides made from BY-SA photos are shared under the same licence."
    cap += "\n\n" + " ".join("#" + h.lstrip("#") for h in p.get("hashtags", []))
    if len(cap) > 2200: raise Skip(f"caption is {len(cap)} characters with credits; the limit is 2,200")
    (out / "caption.txt").write_text(cap)
    pics = " ".join(f'<img src="{f.name}" width="260">' for f in files)
    (out / "README.md").write_text(f"{pics}\n\n```\n{cap}\n```\n")
    return files, cap, ai


MUTATION = """mutation($input: CreatePostInput!) { createPost(input: $input) {
  ... on PostActionSuccess { post { id dueAt } } ... on MutationError { message } } }"""


def queue(files, cap, ai, due):
    base = f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/{os.environ['MEDIA_SHA']}/"
    meta = {"type": "post", "shouldShareToFeed": True, "isAiGenerated": ai}
    body = {"channelId": (os.environ.get("BUFFER_CHANNEL_ID") or CFG["buffer_channel_id"]), "text": cap, "schedulingType": "automatic",
            "mode": "customScheduled", "dueAt": due.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "assets": [{"image": {"url": base + f.relative_to(ROOT).as_posix()}} for f in files],
            "metadata": {"instagram": meta}}
    r = requests.post("https://api.buffer.com", json={"query": MUTATION, "variables": {"input": body}},
                      headers={"Authorization": f"Bearer {os.environ['BUFFER_API_KEY']}"}, timeout=90)
    r.raise_for_status(); j = r.json(); res = (j.get("data") or {}).get("createPost") or {}
    if "post" not in res: raise RuntimeError(f"Buffer refused the post: {res.get('message') or j.get('errors')}")
    return res["post"]


def main():
    a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("--dry", action="store_true")
    a.add_argument("--stage", choices=["render", "publish"], default="render"); a = a.parse_args()
    src = pathlib.Path(a.file); day = json.loads(src.read_text()); outdir = ROOT / "out" / src.stem
    date = dt.date.fromisoformat(day["date"]); log = outdir / "result.json"
    if a.stage == "render":
        used = json.loads(USED.read_text()) if USED.exists() else {}; res = []
        for n, p in enumerate(day["posts"], 1):
            try:
                trial = dict(used)
                files, cap, ai = build(p, outdir / f"{n:02d}", trial); used = trial
                res.append(dict(n=n, slot=p["slot"], ok=True, ai=ai, files=[f.relative_to(ROOT).as_posix() for f in files]))
                print(f"post {n}: ready, {len(files)} slides")
            except (Skip, requests.RequestException, OSError) as e:
                res.append(dict(n=n, slot=p.get("slot"), ok=False, why=str(e))); print(f"post {n}: SKIPPED, {e}")
        outdir.mkdir(parents=True, exist_ok=True)
        log.write_text(json.dumps(res, indent=1)); USED.write_text(json.dumps(used, indent=1))
        return
    if a.dry or not CFG["publish"]:
        print("publishing is off in config.json"); return
    res, failed = json.loads(log.read_text()), False
    for r in res:
        if not r["ok"] or r.get("buffer_id"): continue
        hh, mm = map(int, r["slot"].split(":"))
        due = dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=ZoneInfo(CFG["timezone"]))
        if due < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5):
            print(f"post {r['n']}: slot already passed"); continue
        try:
            q = queue([ROOT / f for f in r["files"]], (outdir / f"{r['n']:02d}" / "caption.txt").read_text(), r["ai"], due)
            r["buffer_id"] = q["id"]; print(f"post {r['n']}: queued for {due:%H:%M}")
        except (RuntimeError, requests.RequestException) as e:
            failed = True; print(f"post {r['n']}: {e}")
        log.write_text(json.dumps(res, indent=1))
    sys.exit(failed)


if __name__ == "__main__":
    main()
