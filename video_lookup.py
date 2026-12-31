"""List real videos on Wikimedia Commons that may be reused and edited commercially.   python video_lookup.py < videos.txt"""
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
(A.ROOT / "out/lookup").mkdir(parents=True, exist_ok=True); (A.ROOT / "out/lookup/videos.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False)); print(len(rows), "videos")
