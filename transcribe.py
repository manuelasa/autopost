"""Word-by-word transcripts of permitted clips.   speech.txt holds one reference per line: commons:ID, nasa:ID, or commons:ID@600-1800 for part of a long one.
Add " | medium.en" after the reference to listen again with a better (slower) model when the words came out wrong."""
import os
import autopost as A, reel_make as R
for ref in filter(None, map(str.strip, (A.ROOT / "speech.txt").read_text().splitlines())):
    ref, _, big = (x.strip() for x in ref.partition("|")); os.environ["WHISPER"] = big or "small.en"
    if big: (A.ROOT / "out/speech" / (R.re.sub(r"\W", "_", ref.split("@")[0]) + ("@" + ref.split("@")[1] if "@" in ref else "") + ".json")).unlink(missing_ok=True)
    try: rows = R.words(ref); print("SPEECH", ref, len(rows), "lines,", R.source(ref.split("@")[0])["title"][:80])
    except Exception as e: print("SPEECH", ref, "REFUSED", e)
