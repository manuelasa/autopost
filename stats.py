"""Ask Buffer how every post did: live or failed, link, likes, comments, shares, saves, reach. Writes out/stats.json."""
import datetime as dt, json, pathlib
import buf
ROOT = pathlib.Path(__file__).parent; rows = []; last = ROOT / "out/stats.json"
old = {r["what"]: r for r in json.loads(last.read_text())} if last.exists() else {}; now = dt.datetime.now(dt.timezone.utc)
Q = "query($i: PostInput!) { post(input: $i) { id status sentAt externalLink error { message } metrics { name value unit } } }"
for f in sorted(ROOT.glob("out/2*/result.json")) + sorted(ROOT.glob("out/reels/*/result.json")):
    r = json.loads(f.read_text())
    for x in (r if isinstance(r, list) else [r]):
        if not x.get("buffer_id"): continue
        try: p = buf.gql(Q, i={"id": x["buffer_id"]})["post"]
        except Exception as e: p = dict(status="unknown", error=dict(message=str(e)[:200]))
        rows.append(dict(what=("reel " if "reels" in str(f) else "carousel ") + f.parent.name, status=p.get("status"), sent=p.get("sentAt"), link=p.get("externalLink"), error=(p.get("error") or {}).get("message"),
                         metrics={m["name"]: m["value"] for m in p.get("metrics") or []}))
        if x.get("trial"): rows[-1]["trial"] = True
        r, was = rows[-1], old.get(rows[-1]["what"], {})
        if was.get("at48"): r["at48"] = was["at48"]  # scored once, so old and new posts are compared at the same age
        elif r["sent"] and r["metrics"] and now - dt.datetime.fromisoformat(r["sent"].replace("Z", "+00:00")) >= dt.timedelta(hours=48): r["at48"] = r["metrics"]
        print("STAT", json.dumps(rows[-1]))
(ROOT / "out/stats.json").write_text(json.dumps(rows, indent=1))
