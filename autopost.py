"""Turns a day's story file into finished carousels and queues them in Buffer.

  python autopost.py posts/2026-12-28.json          render, and publish if config says so
  python autopost.py posts/2026-12-28.json --dry    render only

Celebrity photos come from Wikimedia Commons. Only licences that allow commercial
use and editing are accepted, and the credit is written into the caption.
"""
import argparse, datetime as dt, hashlib, html, io, json, os, pathlib, re, sys, time
from zoneinfo import ZoneInfo
import cv2, numpy as np, requests
from PIL import Image, ImageDraw, ImageFont, ImageOps
import buf, guide, look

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


def fresh(p, now=None):
    """Refuse a story that did not break in the 24 hours (news_window_hours) before its block ended."""
    now = now or dt.datetime.now(dt.timezone.utc); kind = p.get("kind", "news")
    if kind in ("fact", "roundup"):  # evergreen facts have no clock; a roundup covers the last 24 hours
        need = 2 if kind == "fact" else 4
        if len(set(p.get("sources", []))) < need: raise Skip(f"a {kind} needs {need} sources")
        if kind == "roundup" and now - dt.datetime.fromisoformat(p["block_end"]) > dt.timedelta(hours=3): raise Skip("this roundup is out of date")
        return
    try: broke, end = (dt.datetime.fromisoformat(p[k]) for k in ("broke_at", "block_end"))
    except (KeyError, ValueError): raise Skip("broke_at and block_end are needed, as full times with an offset")
    if not (broke.tzinfo and end.tzinfo): raise Skip("broke_at and block_end need a time offset")
    if len(set(p.get("sources", []))) < 2: raise Skip("two sources are needed")
    start = end - dt.timedelta(hours=CFG["news_window_hours"])
    if not start <= broke <= end: raise Skip(f"story broke at {broke:%d %b %H:%M}, outside the last {CFG['news_window_hours']} hours")
    if end > now + dt.timedelta(minutes=5): raise Skip("the block has not ended yet")
    if now - end > dt.timedelta(hours=2, minutes=30): raise Skip("too late to post this block's story")


def mix(p, date, src):
    """At most 1 old-story carousel and 2 roundups a day. When both are used up, an old story may still fill an empty block."""
    kind = p.get("kind", "news"); seen = []
    if kind not in ("fact", "roundup"): return
    for f in (ROOT / "posts").glob(f"{date}-*.json"):
        if f.stem != src.stem: seen += [q.get("kind", "news") for q in json.loads(f.read_text())["posts"] if q.get("ok")]
    facts, rounds = seen.count("fact"), seen.count("roundup")
    if kind == "roundup" and rounds >= CFG["roundups_per_day"]: raise Skip(f"{rounds} roundups already today: use news, or a fact if there is none")
    if kind == "fact" and facts >= CFG["facts_per_day"] and rounds < CFG["roundups_per_day"]: raise Skip("today's old story is used: use news from the last 24 hours, or a roundup")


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


def _search(q, width=2000, tries=3):
    """The search sometimes answers with nothing by mistake, so an empty answer is asked again."""
    for i in range(tries):
        pages = [p for p in _search_once(q, width) if p.get("imageinfo")]
        if pages or i == tries - 1: return pages
        time.sleep(4 * (i + 1))


def _search_once(q, width):
    j = _get("https://commons.wikimedia.org/w/api.php", format="json", action="query",
             generator="search", gsrnamespace=6, gsrlimit=50,
             gsrsearch=f"{q} filetype:bitmap filew:>{width}", prop="imageinfo", iiprop="size|url|extmetadata",
             iiurlwidth=3840).json()
    return list(j.get("query", {}).get("pages", {}).values())


def candidates(name, person, extra=""):
    """Photos whose title names the subject and whose licence allows this use, best first."""
    pages = _search(f'intitle:"{name}" {extra}'.strip())
    if not person:  # photos the Commons community voted best come first
        pages += [p for p in _search(f'intitle:"{name}" {extra} haswbstatement:P6731'.replace("  ", " "), tries=1)]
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
        best = _plain(m, "Assessments").lower()
        prize = 60 if "featured" in best or "potd" in best else 40 if "quality" in best else 20 if "valued" in best else 0
        score = (yr if person else 2000 + prize) + (4 if info["height"] >= info["width"] else 0) - (3 if re.search(r" (and|&|with) ", title) else 0)
        out.append((score, dict(id=p["pageid"], title=title, url=info.get("thumburl") or info["url"],
                                artist=artist[:60] or "Unknown", licence=lic, size=f"{info['width']}x{info['height']}", date=_plain(m, "DateTimeOriginal")[:10], licence_url=_plain(m, "LicenseUrl"),
                                page=f"commons.wikimedia.org/?curid={p['pageid']}")))
    return [c for _, c in sorted(out, key=lambda x: -x[0])]


def face_box(img):
    """Box around the largest clear face (YuNet, MIT licence), forehead to chin."""
    small = img.convert("RGB"); k = min(1, 1280 / max(small.size)); small = small.resize((round(img.width * k), round(img.height * k)))
    a = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2BGR)
    f = cv2.FaceDetectorYN.create(str(ROOT / "models/yunet.onnx"), "", (a.shape[1], a.shape[0]), .8, .3, 50).detect(a)[1]
    if f is None: return None
    x, y, w, h = max(f, key=lambda b: b[2] * b[3])[:4] / k; x, y = max(x, 0), max(y, 0)
    return [int(x), int(y), int(min(w, img.width - x)), int(min(h, img.height - y))]


def sharp(img, box=None):
    """How crisp the subject is once it is at slide size. Soft or blurry photos score low."""
    a = np.asarray((img.crop((box[0], box[1], box[0] + box[2], box[1] + box[3])) if box else img).convert("L"))
    k = (320 / a.shape[0]) if box else (1400 / max(a.shape)); a = cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(a, cv2.CV_64F).var())


def commons_photo(name, person, used, taken, extra=""):
    today = dt.date.today()
    found = candidates(name, person, "" if person else extra)
    if person and extra:
        want = [c for c in found if extra == str(c["id"]) or extra.lower() in c["title"].lower()]
        found = want + [c for c in found if c not in want]  # the chosen look first, any other good photo if it fails
    for c in found[:14]:
        last = used.get(str(c["id"]))
        if c["id"] in taken or (last and (today - dt.date.fromisoformat(last)).days < CFG["photo_repeat_days"]):
            continue
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(_get(c["url"]).content))).convert("RGB")
        box = face_box(img) if person else None
        if person and (not box or box[3] < CFG["min_face"]):
            print(f"  {name}: {c['title'][:60]!r} passed over, face {box and box[3]}"); continue
        s = sharp(img, box)
        print(f"  {name}: {c['title'][:60]!r} {img.width}x{img.height} face {box and box[3]} sharp {s:.0f}")
        if s < CFG["min_sharp_face" if person else "min_sharp_place"]:
            continue
        taken.add(c["id"]); used[str(c["id"])] = today.isoformat()
        return img, box, c
    raise Skip(f"no crisp licensed photo of {name}")


def credits_text(rows):
    """rows: list of (slide numbers, photo). Licence links are listed once, underneath."""
    out = [f"{', '.join(map(str, sorted(set(n))))}. {c['artist']}, {c['licence']}, {c['page']}" for n, c in rows]
    links = sorted({re.sub("^https?://", "", c["licence_url"]).rstrip("/") for _, c in rows if c["licence_url"]
                    and not re.match(r"CC0|Public domain", c["licence"], re.I)})
    text = "Photos via Wikimedia Commons, all edited (cropped, relit, combined, text added):\n" + "\n".join(out)
    if links: text += "\nLicences: " + ", ".join(links)
    if any("BY-SA" in c["licence"] for _, c in rows): text += "\nSlides made from BY-SA photos are shared under the same licence."
    return text


# ---------- slides ----------
def _rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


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


def layout(text, cover, by=None):
    text = f"\u201c{text}\u201d".upper() if by else text.upper(); top_max, max_lines = (208, 4) if cover else (170, 4) if by else (125, 3)
    size = top_max
    while size > 70:
        lines = wrap(text, size, W - 56)
        if lines and (len(lines) <= 3 or (len(lines) <= max_lines and size <= 150)): break
        size -= 4
    else:
        raise Skip(f"headline too long: {text}")
    step = int(size * .82); block = step * len(lines); y0 = H - 82 - block - (74 if by else 0)
    return size, lines, step, y0, min(H, y0 + 150)


def zoom(img, box, w, h, face, cy=.45, cx=.5):
    """Crop to w x h with the face at a set share of the height. Never enlarges a photo by more than a tenth."""
    k = max(w / img.width, h / img.height)
    if box: k = max(k, min(face * h / box[3], 1.1))
    t = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    x, y = (t.width - w) / 2, (t.height - h) * .42
    if box: x, y = (box[0] + box[2] / 2) * k - w * cx, (box[1] + box[3] / 2) * k - h * cy
    x, y = int(min(max(x, 0), t.width - w)), int(min(max(y, 0), t.height - h)); return t.crop((x, y, x + w, y + h))


def hero(img, box, h, share):
    """Person placed large on an empty canvas, reaching below the headline fade. Returns picture and mask."""
    fy = box[1] + box[3] / 2; cy = .49 * h
    k = min(max(share * h / box[3], (h - 120 - cy) / (img.height - fy)), 1.1)
    t = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    x, y = int(W / 2 - (box[0] + box[2] / 2) * k), int(cy - fy * k)
    m = look.cutout(t); ramp = np.clip(np.minimum(np.arange(t.width), np.arange(t.width)[::-1]) / 70, 0, 1).astype(np.float32)
    m = m * ramp ** 1.5  # where the photo itself ends, fade out instead of showing a hard edge
    can = Image.new("RGB", (W, h)); can.paste(t, (x, y))
    mm = Image.new("F", (W, h)); mm.paste(Image.fromarray(m, "F"), (x, y)); return can, np.asarray(mm).copy()


def render(text, pic, cover=False, by=None, seed=0):
    size, lines, step, y0, photo_h = layout(text, cover, by)
    slide = Image.new("RGB", (W, H), "black"); slide.paste(pic, (0, 0))
    a = np.asarray(slide).astype(np.float32); start, end = y0 - 230, y0 + 10
    ramp = 1 - np.clip((np.arange(H) - start) / (end - start), 0, 1) ** 1.3
    slide = Image.fromarray((a * ramp[:, None, None]).astype(np.uint8))
    slide = look.grain(slide, seed); fill = look.foil(W, H, _rgb(CFG["accent"]), _rgb(CFG["accent_dark"]), seed)
    mask = Image.new("L", (W, H)); d = ImageDraw.Draw(mask); f = ImageFont.truetype(FONT, size)
    for i, l in enumerate(lines):
        d.text((34 if by else W / 2, y0 + i * step + step), l, font=f, fill=255, anchor="ls" if by else "ms")
    slide.paste(fill, (0, 0), mask); d = ImageDraw.Draw(slide)
    if by: d.text((36, H - 78), by.upper(), font=ImageFont.truetype(FONT, 66), fill=(214, 214, 214), anchor="ls")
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
    return slide


# ---------- posts ----------
def check(p):
    s = p["slides"]
    if not 2 <= len(s) <= 10: raise Skip("needs 2 to 10 slides")
    if len(p.get("sources", [])) < 2: raise Skip("needs two sources")
    if len(p.get("hashtags", [])) > 5: raise Skip("more than five hashtags")
    if p.get("sponsored") and any({"person", "people"} & set(x["photo"]) for x in s):
        raise Skip("sponsored posts can't show celebrity photos")


def picture(ph, h, n, find, seed):
    """Make one slide's picture, W wide and h tall, from its description in the story file."""
    mood = ph.get("mood") or look.ORDER[n % len(look.ORDER)]
    if "file" in ph:
        return look.scene(zoom(Image.open(ROOT / ph["file"]).convert("RGB"), None, W, h, 0), ph.get("mood"))
    if "people" in ph:
        k = len(ph["people"]); w = (W - 6 * (k - 1)) // k + 1
        return look.strips([zoom(*(find(x, True) if isinstance(x, str) else find(x["person"], True, x)), w, h, .30) for x in ph["people"]], h)
    if "person" not in ph:
        return look.scene(zoom(*find(ph["thing"], False, ph), W, h, 0), ph.get("mood"))
    img, box = find(ph["person"], True, ph); share = .29 if any("person" in p for p in ph.get("panels", [])) else .40; share = ph.get("face", share)
    if ph.get("panels"):
        ims, moods, wide = [], [], int(W / len(ph["panels"]) + 150)
        for i, p in enumerate(ph["panels"]):
            who = "person" in p; im, b = find(p["person" if who else "thing"], who, p)
            if who:  # another look of someone: a full portrait of its own, inside its own panel
                c = zoom(im, b, wide, h, p.get("face", .27), .27, (.40 if i == 0 else .60) if len(ph["panels"]) == 2 else .5); im = look.portrait(c, look.cutout(c), p.get("mood") or look.ORDER[i], seed + i)
            ims.append(im); moods.append(None if who else p.get("mood") or look.ORDER[i])
        back = look.worlds(ims, moods, h)
        pic = look.hero(back, *hero(img, box, h, share), mood)
    else:
        crop = zoom(img, box, W, h, ph.get("face", .36), .30 if ph.get("face", .36) < .25 else .45); pic = look.portrait(crop, look.cutout(crop), mood, seed, bool(ph.get("hidden")))
    for i, p in enumerate(ph.get("insets", [])[:2]):
        person = "person" in p; im, b = find(p["person" if person else "thing"], person, p)
        c = zoom(im, b, 640, 640, .42); c = look.pil(look.natural(look.f32(c))) if person else look.scene(c, p.get("mood"))
        look.circle(pic, c, 205 if i == 0 else W - 205, h - 330, 175)
    return pic


def build(p, out, used):
    check(p); out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.*"): old.unlink()
    rows, places, faces, taken, files, ai, now = [], {}, {}, set(), [], False, 0

    def find(name, person, ph={}):
        key = (name, ph.get("with", ""))
        if not person and key in places:  # the same place may appear on the cover and again later
            img, row = places[key]; row[0].append(now); return img, None
        if person and ph.get("same") and name in faces:  # the reveal after a mystery slide uses the same photo
            img, box, row = faces[name]; row[0].append(now); return img, box
        try:
            img, box, c = commons_photo(name, person, used, taken, ph.get("with", ""))
        except Skip:
            if person or "backup" not in ph: raise
            img, box, c = commons_photo(ph["backup"], False, used, taken)
        row = ([now], c); rows.append(row)
        if not person: places[key] = (img, row)
        else: faces[name] = (img, box, row)
        return img, box

    for i, s in enumerate(p["slides"]):
        now = i + 1; ph = s["photo"]; ai |= bool(ph.get("ai"))
        pic = picture(ph, layout(s["text"], i == 0, s.get("by"))[-1], i, find, seed=len(files) * 7 + len(p["caption"]))
        f = out / f"{i + 1:02d}.jpg"; render(s["text"], pic, i == 0, s.get("by"), seed=i + len(p["caption"])).save(f, quality=96, subsampling=0); files.append(f)
    cap = p["caption"].strip() + ("\n\n" + credits_text(rows) if rows else "")
    cap += "\n\n" + " ".join("#" + h.lstrip("#") for h in p.get("hashtags", []))
    if len(cap) > 2200: raise Skip(f"caption is {len(cap)} characters with credits; the limit is 2,200")
    (out / "caption.txt").write_text(cap)
    pics = " ".join(f'<img src="{f.name}" width="260">' for f in files)
    (out / "README.md").write_text(f"{pics}\n\n```\n{cap}\n```\n")
    return files, cap, ai


def queue(files, cap, ai, due):
    return buf.create(os.environ.get("BUFFER_CHANNEL_ID") or CFG["buffer_channel_id"], "post", files, cap, due, ai)


def lookup(line):
    """List the licensed photos of a person or place and save a numbered contact sheet to choose from by eye.
    `Zendaya | Paris` keeps only titles containing Paris."""
    name, _, words = (x.strip() for x in line.partition("|"))
    found = [c for c in candidates(name, True) or candidates(name, False) if words.lower() in c["title"].lower()][:20]
    sheet = Image.new("RGB", (5 * 300, ((len(found) + 4) // 5) * 420 or 1), "black"); d = ImageDraw.Draw(sheet)
    for n, c in enumerate(found):
        print("PHOTO", c["id"], c["size"], c["date"], c["licence"], "|", c["title"][:110])
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(_get(c["url"].replace("/3840px-", "/960px-")).content))).convert("RGB"); im.thumbnail((292, 380))
        x, y = n % 5 * 300, n // 5 * 420; sheet.paste(im, (x + 4, y + 36)); d.text((x + 6, y + 2), str(c["id"]), font=ImageFont.truetype(FONT, 32), fill="yellow")
    (ROOT / "out/lookup").mkdir(parents=True, exist_ok=True); sheet.save(ROOT / "out/lookup" / f"{re.sub('[^a-z0-9]+', '-', line.lower())}.jpg", quality=85)


def main():
    if sys.argv[1:2] == ["lookup"]: return [print("==", n) or lookup(n) for n in sys.argv[2:]]
    a = argparse.ArgumentParser(); a.add_argument("file"); a.add_argument("--dry", action="store_true")
    a.add_argument("--stage", choices=["render", "publish"], default="render"); a = a.parse_args()
    src = pathlib.Path(a.file); day = json.loads(src.read_text()); outdir = ROOT / "out" / src.stem
    date = dt.date.fromisoformat(day["date"]); log = outdir / "result.json"
    if a.stage == "render":
        used = json.loads(USED.read_text()) if USED.exists() else {}; res = []
        old = {r["n"]: r for r in json.loads(log.read_text())} if log.exists() else {}
        for n, p in enumerate(day["posts"], 1):
            try:
                # Every post ends with one of the page's two fixed lines, taking turns.
                p["slides"][-1]["text"] = CFG["closers"][(date.toordinal() * len(CFG["slots"]) + (CFG["slots"].index(p["slot"]) if p["slot"] in CFG["slots"] else 0) + n) % len(CFG["closers"])]
                mark = hashlib.md5(json.dumps({k: v for k, v in p.items() if k != "ok"}, sort_keys=True).encode()).hexdigest(); was = old.get(n, {})
                if was.get("buffer_id") or (was.get("ok") and was.get("mark") == mark):  # already made: only the go-ahead changed
                    res.append(was); print(f"post {n}: unchanged"); continue
                for i in was.get("photos", []): used.pop(str(i), None)  # a new version may use the same photos
                if "block_end" in p or p.get("kind") in ("fact", "roundup"):
                    fresh(p); mix(p, date, src)
                    if bad := guide.problems(p): raise Skip("guide: " + "; ".join(bad))
                trial = dict(used)
                files, cap, ai = build(p, outdir / f"{n:02d}", trial); new = [i for i in trial if i not in used]; used = trial
                res.append(dict(n=n, slot=p["slot"], ok=True, ai=ai, mark=mark, photos=new, files=[f.relative_to(ROOT).as_posix() for f in files]))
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
        if not day["posts"][r["n"] - 1].get("ok"): print(f"post {r['n']}: preview only, add \"ok\": true after looking at it"); continue
        hh, mm = map(int, r["slot"].split(":"))
        due = dt.datetime(date.year, date.month, date.day, hh, mm, tzinfo=ZoneInfo(CFG["timezone"]))
        soon = dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=6)
        try:
            fresh(day["posts"][r["n"] - 1])
            due = max(due, soon.astimezone(due.tzinfo))  # a slow run posts a little late, never stale
            q = queue([ROOT / f for f in r["files"]], (outdir / f"{r['n']:02d}" / "caption.txt").read_text(), r["ai"], due)
            r["buffer_id"] = q["id"]; print(f"post {r['n']}: queued for {due:%H:%M}")
        except Skip as e:
            r.update(ok=False, why=str(e)); print(f"post {r['n']}: SKIPPED, {e}")
        except (RuntimeError, requests.RequestException) as e:
            failed = True; print(f"post {r['n']}: {e}")
        log.write_text(json.dumps(res, indent=1))
    sys.exit(failed)


if __name__ == "__main__":
    main()
