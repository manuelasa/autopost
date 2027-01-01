"""The page teaches itself. After every results check this scores each post and rewrites WHAT_WORKS.md, which every run must follow.
  python3 learn.py                          rewrite WHAT_WORKS.md from out/stats.json
  python3 learn.py next 2027-01-01 15:09    what this slot should do: REPEAT what works, or TRY something new"""
import datetime as dt, json, math, pathlib, re, sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).parent; CFG = json.loads((ROOT / "config.json").read_text())
LABELS = {
    "topic": ["celebrity", "business", "tech", "sport", "science", "culture"],
    "style": ["underdog", "heart", "funny", "big-number", "first-ever", "hidden-story", "prediction", "rivalry", "how-it-works"],
    "hook": ["surprise", "money", "question", "quote", "record"]}
NEED = 5      # no label is favoured or cut back before it has this many scored posts
PULL = 3      # every group is pulled toward the average as if it had this many average posts, so one lucky post cannot lead
NEW = 3       # of the 10 slots a day, how many try something new
POINTS = {"Shares": 10, "Follows": 10, "Reactions": 5, "Saves": 3, "Comments": 2}  # Instagram names watch time, likes and sends; follows are our own goal
TRIAL_AT = 200  # followers reportedly needed on a professional account before Instagram allows trial Reels


def label_problems(p):
    lab = p.get("labels") or {}
    who = str(p.get("send_to") or "").strip()
    vague = len(who.split()) < 4 or re.search(r"\b(everyone|everybody|anyone|anybody|people|all my friends)\b", who, re.I)
    bad = ['send_to must name one real kind of person and why, like "a friend who never gives up". If you cannot, choose another story'] if vague else []
    return bad + [f'labels.{k} must be one of: {", ".join(v)}' for k, v in LABELS.items() if lab.get(k) not in v]


def score(m, seconds=0):
    """Shares and follows first, then likes, then saves and comments, per account reached. Reach itself counts a little, as it is mostly luck."""
    reach = m.get("Reach") or 0
    s = 100 * sum(w * (m.get(k) or 0) for k, w in POINTS.items()) / (reach + 30) + 5 * math.log10(1 + reach)
    if seconds and reach: s += 10 * min(1, (m.get("Avg. Watch Time (sec)") or 0) / seconds) * reach / (reach + 10)
    return s


def story(what):
    """The labels and clip length of a post, from its own file, or from labels.json for posts made before labels existed."""
    kind, stem = what.split(" ", 1); f = ROOT / ("reels" if kind == "reel" else "posts") / f"{stem}.json"
    if not f.exists(): return {}, 0
    d = json.loads(f.read_text()); p = d if kind == "reel" else d["posts"][0]; old = ROOT / "labels.json"
    lab = p.get("labels") or (json.loads(old.read_text()).get(what) if old.exists() else None) or {}
    return lab, sum(b - a for a, b in p.get("cut", []))


def rank(rows):
    """{kind: {label: {value: (posts, score against the average, verdict)}}}, using each post's numbers from when it was 48 hours old."""
    out = {}
    for kind in ("reel", "carousel"):
        done = []
        for r in rows:
            if r["what"].split(" ")[0] == kind and r.get("at48"):
                lab, sec = story(r["what"]); done.append((lab, score(r["at48"], sec)))
        mean = sum(s for _, s in done) / len(done) if done else 0; out[kind] = {"posts": len(done)}
        for key, values in LABELS.items():
            out[kind][key] = {}
            for v in values:
                got = [s for lab, s in done if lab.get(key) == v]; n = len(got)
                ratio = (sum(got) + PULL * mean) / (n + PULL) / mean if mean else 1
                out[kind][key][v] = (n, ratio, "testing" if n < NEED else "more" if ratio >= 1.15 else "less" if ratio <= .85 else "normal")
    return out


def is_new(day, slot):
    """Exactly NEW of the day's slots try something new, and they move every day so the time of day does not decide the result."""
    slots = sorted(CFG["slots"] + CFG["reel_slots"]); return (slots.index(slot) * 3 + day.toordinal()) % len(slots) < NEW


def is_series(day, slot):
    """config.json "series_per_day" Reels a day belong to the series. They move every day, so the time of day does not decide the result."""
    slots = sorted(CFG["reel_slots"])
    return slot in slots and day >= dt.date(2027, 1, 2) and (slots.index(slot) * 2 + day.toordinal()) % len(slots) < CFG.get("series_per_day", 0)


def trial(day, slot, rows):
    """A Reel that tries something new goes to non-followers first, once the page is big enough. Buffer gives no follower count, so the follows each
    carousel brought are added up; config.json "followers" can be set by hand when the real number is known. One failed trial Reel stops them."""
    have = max(CFG.get("followers", 0), sum(r["metrics"].get("Follows") or 0 for r in rows))
    return slot in CFG["reel_slots"] and have >= TRIAL_AT and is_new(day, slot) and not any(r.get("trial") and r.get("error") for r in rows)


def advice(day, slot, rows):
    kind = "reel" if slot in CFG["reel_slots"] else "carousel"; r = rank(rows)[kind]; lines = []
    made = [story(f"{kind} {f.stem}")[0] for f in (ROOT / ("reels" if kind == "reel" else "posts")).glob("*.json") if f.stem != f"{day}-{slot.replace(':', '')}"]
    new = is_new(day, slot); lines.append(f"{kind} {day} {slot}: " + ("TRY SOMETHING NEW" if new else "REPEAT WHAT WORKS"))
    if is_series(day, slot): lines.append('  SERIES REEL: "They said it years ago. Then it happened." Follow section 1b of REEL_BRIEF.md. This comes before the advice below.')
    for key in LABELS:
        g = r[key]; best = [v for v in g if g[v][2] == "more"]; less = [v for v in g if g[v][2] == "less"]; test = sorted((v for v in g if g[v][2] == "testing"), key=lambda v: sum(x.get(key) == v for x in made))
        if new: lines.append(f"  {key}: pick one still being tested, fewest posts first: " + (", ".join(test) or "all tested, pick any not marked less"))
        else: lines.append(f"  {key}: " + (f"prefer {', '.join(best)}" if best else "no proven winner yet, pick the strongest story") + (f"; avoid {', '.join(less)}" if less else ""))
    if not new and not any(r["style"][v][2] == "more" for v in r["style"]) and r["style"]["heart"][2] == "testing":
        lines.append("  early hint only: an ordinary person meeting a famous one (style heart) had the most reach so far. Choose it if the story is just as strong.")
    return "\n".join(lines)


def page(rows):
    r = rank(rows); word = {"more": "DO MORE", "less": "DO LESS", "normal": "average", "testing": "still testing"}
    o = ["# What the audience wants", "", "Written by `learn.py` after every results check. Do not edit by hand: it is replaced each time.",
         "Each post is scored once, when it is 48 hours old. Shares and follows count most, then likes, then saves and comments, per account reached;",
         f"Reels also count watch time. A label needs {NEED} scored posts before it is favoured or cut back. 1.00 is the page average.", ""]
    for kind, name in (("reel", "Reels"), ("carousel", "Carousels")):
        o += [f"## {name}: {r[kind]['posts']} posts scored", ""]
        for key in LABELS:
            seen = sorted(((v, *x) for v, x in r[kind][key].items() if x[0]), key=lambda x: -x[2])
            o.append(f"- **{key}**: " + ("; ".join(f"{v} {ratio:.2f} ({n} posts, {word[k]})" for v, n, ratio, k in seen) or "nothing scored yet"))
        o.append("")
    return "\n".join(o)


if __name__ == "__main__":
    f = ROOT / "out/stats.json"; rows = json.loads(f.read_text()) if f.exists() else []
    if sys.argv[1:2] == ["next"]: print(advice(dt.date.fromisoformat(sys.argv[2]), sys.argv[3], rows))
    else: (ROOT / "WHAT_WORKS.md").write_text(page(rows)); print(page(rows))
