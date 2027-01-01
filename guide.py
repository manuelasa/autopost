"""The reach checklist every post must pass.   python3 guide.py posts/2026-12-31-1021.json"""
import json, re, sys
import learn

BANNED = {"fyp", "foryou", "foryoupage", "viral", "explore", "explorepage", "trending", "instagood", "love", "follow", "followme",
          "like4like", "likeforlike", "f4f", "followforfollow", "reels"}
BAIT = re.compile(r"\b(tag|like and|comment)\b.{0,25}\b(friends?|below|to win|yes|win)\b|follow for follow|you won'?t believe", re.I)


TWISTS = {"money-trail", "before", "hidden-link", "scale", "what-next", "overlooked-person"}


def twist_problems(p):
    """Every carousel needs one true detail that the big pages leave out. See step 4 of STORY_BRIEF.md."""
    t = p.get("twist") or {}; n = t.get("slide")
    if not isinstance(t, dict) or not t: return ["twist is missing: the true detail that big pages leave out"]
    out = []
    if t.get("type") not in TWISTS: out.append("twist type must be one of: " + ", ".join(sorted(TWISTS)))
    if len(str(t.get("text", "")).split()) < 5: out.append("twist text must say the detail in a full sentence")
    if not isinstance(n, int) or not 3 <= n < len(p["slides"]): out.append("twist slide must be a number from 3 to the slide before the follow line")
    if t.get("source") not in p.get("sources", []): out.append("twist source must be one of the links in sources")
    return out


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
    return out + twist_problems(p)


GOALS = {"love", "watch", "share", "save", "engage", "repost", "follow"}


def reel_problems(p):
    out, cap, tags = [], p.get("caption", "").strip(), [t.lstrip("#").lower() for t in p.get("hashtags", [])]
    for k in ("date", "slot", "clip", "head", "cut", "caption", "hashtags", "sources", "goals", "why", "story"):
        if not p.get(k): out.append(f"{k} is missing")
    if out: return out
    sec = sum(b - a for a, b in p["cut"])
    if not 12 <= sec <= 75: out.append(f"{sec:.0f} seconds, needs 12 to 75")
    if any(b - a < 1 for a, b in p["cut"]): out.append("every cut must last at least 1 second")
    if len(p["head"]) != 2 or not 3 <= len(" ".join(p["head"]).split()) <= 11: out.append("headline needs two lines, 3 to 11 words in all")
    if not 120 <= len(cap) <= 900: out.append(f"caption is {len(cap)} characters, needs 120 to 900")
    if len(cap.split("\n")[0]) > 125: out.append("first caption line is over 125 characters")
    if "?" not in cap: out.append("caption has no question")
    if not 3 <= len(tags) <= 5 or len(set(tags)) < len(tags) or BANNED & set(tags): out.append("needs 3 to 5 specific hashtags")
    if BAIT.search(cap + " " + " ".join(p["head"])): out.append("engagement bait, which Instagram demotes")
    if len(set(p["sources"])) < 2: out.append("needs two sources for the facts")
    st = p["story"]; ts = [0] + [x["t"] for x in st] + [sec]
    if len(st) < 3 or any(b - a > 18 or b - a < 2 for a, b in zip(ts, ts[1:])): out.append("needs 3 or more story lines of our own, one every 2 to 18 seconds; without them Instagram treats the Reel as a repost")
    if any(not 1 <= len(x["text"]) <= 2 or len(" ".join(x["text"]).split()) > 12 for x in st): out.append("a story line has one or two lines and at most 12 words")
    if not set(p["goals"]) & GOALS: out.append("name at least one goal: " + ", ".join(sorted(GOALS)))
    return out


if __name__ == "__main__":
    bad = [f"{f}: {x}" for f in sys.argv[1:] for d in [json.load(open(f))] for p in d.get("posts", [d]) for x in (reel_problems(p) if "clip" in p else problems(p)) + learn.label_problems(p)]
    print("\n".join(bad) or "guide: all passed"); sys.exit(bool(bad))
