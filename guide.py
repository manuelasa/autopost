"""The reach checklist every post must pass.   python3 guide.py posts/2026-12-31-1021.json"""
import json, re, sys

BANNED = {"fyp", "foryou", "foryoupage", "viral", "explore", "explorepage", "trending", "instagood", "love", "follow", "followme",
          "like4like", "likeforlike", "f4f", "followforfollow", "reels"}
BAIT = re.compile(r"\b(tag|like and|comment)\b.{0,25}\b(friends?|below|to win|yes|win)\b|follow for follow|you won'?t believe", re.I)


def problems(p):
    s, cap, tags, out = p["slides"], p.get("caption", "").strip(), [t.lstrip("#").lower() for t in p.get("hashtags", [])], []
    words = [len(re.findall(r"\S+", x.get("text", ""))) for x in s]
    if not 8 <= len(s) <= 10: out.append(f"{len(s)} slides, needs 8 to 10")
    if not 4 <= words[0] <= 12: out.append(f"cover has {words[0]} words, needs 4 to 12")
    out += [f"slide {n} has {w} words, needs 14 or fewer" for n, w in enumerate(words[1:-1], 2) if w > 14]
    if not any("?" in x.get("text", "") for x in s[1:-1]): out.append("no slide asks a question that the next one answers")
    first = s[0].get("photo", {})
    if not {"person", "people", "file", "thing"} & set(first): out.append("cover has no picture")
    if not 120 <= len(cap) <= 900: out.append(f"caption is {len(cap)} characters, needs 120 to 900")
    if len(cap.split("\n")[0]) > 125: out.append("first caption line is over 125 characters, so it gets cut off")
    if "?" not in cap: out.append("caption has no question")
    if not 3 <= len(tags) <= 5: out.append(f"{len(tags)} hashtags, needs 3 to 5")
    if len(set(tags)) < len(tags) or BANNED & set(tags): out.append("hashtags are repeated or generic")
    if BAIT.search(cap + " " + " ".join(x.get("text", "") for x in s[:-1])): out.append("engagement bait, which Instagram demotes")
    return out


if __name__ == "__main__":
    bad = [f"post {n}: {x}" for f in sys.argv[1:] for n, p in enumerate(json.load(open(f))["posts"], 1) for x in problems(p)]
    print("\n".join(bad) or "guide: all passed"); sys.exit(bool(bad))
