"""Prove Buffer accepts our files, using drafts that never publish and are deleted straight after."""
import datetime as dt, sys
import autopost as A, buf
ch = A.CFG["buffer_channel_id"]; due = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=20)
for kind, f in (("post", sorted((A.ROOT / "out/2026-12-31-test/01").glob("*.jpg"))[:3]), ("reel", [A.ROOT / "out/clips/53867594_1590_1660.mp4"])):
    try:
        p = buf.create(ch, kind, f, "Connection test. Draft only.", due, draft=True, cover_ms=1000); print("CHECK", kind, "accepted as", p["status"], p["id"])
        print("CHECK deleted", buf.gql("mutation($i: DeletePostInput!) { deletePost(input: $i) { __typename } }", i={"id": p["id"]}))
    except Exception as e: print("CHECK", kind, "FAILED", type(e).__name__, str(e)[:500])
