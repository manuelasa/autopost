"""Word-by-word transcripts of permitted clips.   speech.txt holds one reference per line: commons:ID or nasa:ID"""
import autopost as A, reel_make as R
for ref in (A.ROOT / "speech.txt").read_text().split():
    try: rows = R.words(ref); print("SPEECH", ref, len(rows), "lines,", R.source(ref)["title"][:80])
    except (A.Skip, A.requests.RequestException) as e: print("SPEECH", ref, "REFUSED", e)
