"""The honest check, on the 1st and 16th of every month. Fixed limits, decided on Jan 1, 2027 before the results were known, so nobody can explain bad numbers away.
Emmanuel relaxed them once, the same day, still before any results: 10,000 to 5,000, 1,000 to 500, 25% to 15%.
  python3 check.py                     verdict for every format, from out/stats.json
  python3 check.py --followers 340     the same, with the real follower count from the Instagram app"""
import datetime as dt, json, statistics, sys
import learn

START = dt.date(2026, 12, 31)   # first post
ENOUGH = 20                     # scored posts before a format gets a verdict
HIT, HITS = 5_000, 3           # this many posts with this reach in 30 days: the format works, do more
FLOOR = 500                   # if the best post in 30 days never passes this, the format is not working
GROW = 1.15                     # the middle post must reach 15% more people than in the 15 days before
GOALS = (10_000, 100_000)       # followers by Dec 31, 2027: the realistic goal and the dream


def group(what):
    if what.startswith("carousel"): return "carousels"
    f = learn.ROOT / "reels" / (what.split(" ", 1)[1] + ".json")
    return "series reels" if f.exists() and json.loads(f.read_text()).get("series") else "regular reels"


def verdict(new, old, age):
    """new and old: reach at 48 hours of the posts from the last 15 days and the 15 days before."""
    both = new + old
    if len(both) < ENOUGH: return "TOO EARLY", f"only {len(both)} scored posts, needs {ENOUGH}"
    hits = sum(x >= HIT for x in both)
    if hits >= HITS: return "DO MORE", f"{hits} posts passed {HIT:,} reach"
    if max(both) < FLOOR:
        if age < 30: return "WATCH", f"no post has passed {FLOOR:,} reach yet, but the page is only {age} days old"
        return "CHANGE", f"not one post passed {FLOOR:,} reach in 30 days"
    if len(new) >= 10 and len(old) >= 10 and statistics.median(new) < GROW * statistics.median(old): return "FIX", "some posts do well, but the usual post is not growing by 15%"
    return "KEEP", "not proven yet, but moving the right way"


def report(rows, today, followers=None):
    age = (today - START).days; left = max(1, (dt.date(2027, 12, 31) - today).days); data = {}
    for r in rows:
        if r.get("trial") or not r.get("at48") or r["at48"].get("Reach") is None: continue
        days = (today - dt.date.fromisoformat(r["sent"][:10])).days
        if 0 <= days <= 32: data.setdefault(group(r["what"]), ([], []))[days > 16].append((r["at48"]["Reach"], r["at48"].get("Shares") or 0))
    o = [f"CHECK {today}, page is {age} days old"]
    for g in ("carousels", "regular reels", "series reels"):
        new, old = data.get(g, ([], [])); v, why = verdict([x for x, _ in new], [x for x, _ in old], age); every = new + old
        o.append(f"{g}: {v}. {why}.")
        if every: o.append(f"  {len(every)} scored posts, usual reach {statistics.median(x for x, _ in every):,.0f}, best {max(x for x, _ in every):,}, shares {sum(s for _, s in every)}")
    bad = [f"{r['what']}: {r['error']}" for r in rows if r.get("error")]
    o.append(f"failed posts: {len(bad)}" + "".join("\n  " + x for x in bad[-5:]))
    if followers is None: o.append("followers: UNKNOWN. Buffer does not give the number. Never guess it: say it is missing and ask Emmanuel for it.")
    else:
        pace = followers / max(1, age); o.append(f"followers: {followers:,}, {pace:.1f} a day so far. At this pace: about {followers + pace * left:,.0f} by Dec 31, 2027.")
        o += [f"  {goal:,} needs {max(0, goal - followers) / left:,.0f} a day from now on" for goal in GOALS]
    return "\n".join(o)


if __name__ == "__main__":
    a = sys.argv; n = int(a[a.index("--followers") + 1].replace(",", "")) if "--followers" in a else None
    print(report(json.loads((learn.ROOT / "out/stats.json").read_text()), dt.datetime.now(learn.ZoneInfo(learn.CFG["timezone"])).date(), n))
