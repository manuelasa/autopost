"""Word-by-word transcripts of permitted clips.   speech.txt holds one reference per line: commons:ID, nasa:ID, or commons:ID@600-1800 for part of a long one"""
import autopost as A, reel_make as R
for ref in filter(None, map(str.strip, (A.ROOT / "speech.txt").read_text().splitlines())):
    try: rows = R.words(ref); print("SPEECH", ref, len(rows), "lines,", R.source(ref.split("@")[0])["title"][:80])
    except Exception as e: print("SPEECH", ref, "REFUSED", e)
