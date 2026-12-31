"""List real videos on Wikimedia Commons and NASA that may be reused and edited commercially.   python video_lookup.py < videos.txt"""
import json, re, sys
import autopost as A
seen, rows = set(), []
for q in filter(None, (x.strip() for x in sys.stdin)):
    j = A._get("https://commons.wikimedia.org/w/api.php", action="query", format="json", generator="search", gsrnamespace=6, gsrlimit=25,
               gsrsearch=f"{q} filetype:video", prop="videoinfo", viprop="size|url|extmetadata|timestamp").json()
    for p in sorted(j.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99)):
        v = (p.get("videoinfo") or [{}])[0]; m = v.get("extmetadata", {}); lic = A._plain(m, "LicenseShortName")
        if p["pageid"] in seen or not A.OK_LICENCE.match(lic): continue
        seen.add(p["pageid"]); rows.append(dict(q=q, id=p["pageid"], title=p["title"][5:], sec=round(v.get("duration") or 0), size=f"{v.get('width')}x{v.get('height')}",
            licence=lic, by=A._plain(m, "Artist")[:60], date=A._plain(m, "DateTimeOriginal")[:10], url=v.get("url"), about=A._plain(m, "ImageDescription")[:160]))
    if "deepcat" in q or "incategory" in q: continue
    for x in A._get("https://images-api.nasa.gov/search", q=q, media_type="video", page_size=15).json()["collection"]["items"]:
        d = x["data"][0]
        if d["nasa_id"] in seen: continue
        seen.add(d["nasa_id"]); rows.append(dict(q=q, id=d["nasa_id"], clip="nasa:" + d["nasa_id"], title=d["title"], licence="NASA", by=d.get("center", "NASA"), date=d.get("date_created", "")[:10], about=d.get("description", "")[:220]))
for r in rows: r.setdefault("clip", f"commons:{r['id']}")
(A.ROOT / "out/lookup").mkdir(parents=True, exist_ok=True); (A.ROOT / "out/lookup/videos.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False)); print(len(rows), "videos")
