"""Download permitted Commons videos listed in clips.txt (page IDs) as 1080p MP4 into out/clips/, with credits."""
import json, subprocess, sys
import autopost as A
out = A.ROOT / "out/clips"; out.mkdir(parents=True, exist_ok=True)
for i in (A.ROOT / "clips.txt").read_text().split():
    if (out / f"{i}.mp4").exists(): continue
    p = A._get("https://commons.wikimedia.org/w/api.php", action="query", format="json", pageids=i, prop="videoinfo", viprop="url|size|extmetadata").json()["query"]["pages"][i]
    v = p["videoinfo"][0]; m = v["extmetadata"]; lic = A._plain(m, "LicenseShortName")
    if not A.OK_LICENCE.match(lic): sys.exit(f"{i}: licence {lic} not allowed")
    raw = f"/tmp/{i}.webm"; open(raw, "wb").write(A._get(v["url"]).content)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-t", "150", "-vf", "scale='min(1920,iw)':-2", "-c:v", "libx264", "-crf", "20", "-preset", "fast", "-maxrate", "8M", "-bufsize", "16M",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", str(out / f"{i}.mp4")], check=True)
    (out / f"{i}.json").write_text(json.dumps(dict(title=p["title"], by=A._plain(m, "Artist"), licence=lic, page=v["descriptionurl"], credit=A._plain(m, "Credit"), about=A._plain(m, "ImageDescription")), indent=1, ensure_ascii=False)); print("CLIP", i, lic)
