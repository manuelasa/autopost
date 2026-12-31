"""Cut the people out of licensed photos for a Reel.   python reel_layers.py reels/NAME.json
The file lists Commons photo IDs: {"cut": ["123"], "scene": ["456"]}. Saves WebP layers and credits in out/reels/NAME/."""
import html, io, json, pathlib, re, sys
import numpy as np
from PIL import Image, ImageOps
import autopost as A, look

src = pathlib.Path(sys.argv[1]); spec = json.loads(src.read_text()); out = A.ROOT / "out/reels" / src.stem
out.mkdir(parents=True, exist_ok=True); credits = {}
for kind in ("cut", "scene"):
    for i in spec.get(kind, []):
        r = A._get("https://commons.wikimedia.org/w/api.php", action="query", format="json", pageids=i, prop="imageinfo",
                   iiprop="url|size|extmetadata", iiurlwidth=3000).json()["query"]["pages"][str(i)]
        info = r["imageinfo"][0]; m = info["extmetadata"]; lic = A._plain(m, "LicenseShortName")
        if not A.OK_LICENCE.match(lic): raise SystemExit(f"{i}: licence {lic} not allowed")
        credits[i] = dict(title=r["title"], by=A._plain(m, "Artist"), licence=lic, link=info["descriptionurl"])
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(A._get(info.get("thumburl") or info["url"]).content))).convert("RGB")
        if kind == "cut":
            a = look.cutout(im); ys, xs = np.nonzero(a > .5); box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
            im.putalpha(Image.fromarray((a * 255).astype(np.uint8))); im = im.crop(box)
        im.thumbnail((2400, 2400)); im.save(out / f"{i}.webp", quality=94); print("LAYER", i, im.size, lic)
(out / "credits.json").write_text(json.dumps(credits, indent=1, ensure_ascii=False))
