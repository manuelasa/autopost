"""Never let a block pass without a post. If a slot has nothing in Buffer 25 minutes after its time, take the oldest reserve post.
  python safety.py plan   prints the file to publish, already moved into posts/ or reels/, or nothing"""
import datetime as dt, json, pathlib, re, sys
from zoneinfo import ZoneInfo

ROOT = pathlib.Path(__file__).parent; CFG = json.loads((ROOT / "config.json").read_text())


def queued(kind, stem):
    f = ROOT / ("out" if kind == "posts" else "out/reels") / stem / "result.json"
    if not f.exists(): return False
    r = json.loads(f.read_text()); return any(x.get("buffer_id") for x in (r if isinstance(r, list) else [r]))


def empty_slots(now):
    for kind, slots in (("posts", CFG["slots"]), ("reels", CFG["reel_slots"])):
        for back in (0, 1):
            day = now.date() - dt.timedelta(days=back)
            for s in slots:
                at = dt.datetime.combine(day, dt.time.fromisoformat(s), tzinfo=now.tzinfo)
                if dt.timedelta(minutes=25) <= now - at <= dt.timedelta(minutes=100):
                    stem = f"{day}-{s.replace(':', '')}"
                    if not any(queued(kind, x) for x in (stem, stem + "-reserve")): yield kind, day, s, stem


def main():
    if not CFG["publish"]: return
    now = dt.datetime.now(ZoneInfo(CFG["timezone"]))
    if now.isoformat() < CFG.get("safety_from", ""): return
    for kind, day, slot, stem in empty_slots(now):
        for f in sorted((ROOT / "reserve" / kind).glob("*.json")):
            d = json.loads(f.read_text())
            if kind == "posts": d["date"] = str(day); d["posts"][0].update(slot=slot, ok=True)
            else: d.update(date=str(day), slot=slot, ok=True)
            new = ROOT / kind / f"{stem}-reserve.json"; new.write_text(json.dumps(d, indent=1, ensure_ascii=False)); f.unlink(); print(new.relative_to(ROOT)); return
        print(f"EMPTY RESERVE for {kind} {stem}", file=sys.stderr)


if __name__ == "__main__": main()
