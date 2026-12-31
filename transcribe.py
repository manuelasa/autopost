"""Word-by-word transcript of a permitted Commons video.   speech.txt holds page IDs; writes out/speech/ID.json"""
import json, subprocess, sys
import numpy as np
import autopost as A
from faster_whisper import WhisperModel
out = A.ROOT / "out/speech"; out.mkdir(parents=True, exist_ok=True); model = None
for i in (A.ROOT / "speech.txt").read_text().split():
    if (out / f"{i}.json").exists(): continue
    p = A._get("https://commons.wikimedia.org/w/api.php", action="query", format="json", pageids=i, prop="videoinfo", viprop="url|extmetadata").json()["query"]["pages"][i]
    v = p["videoinfo"][0]; lic = A._plain(v["extmetadata"], "LicenseShortName")
    if not A.OK_LICENCE.match(lic): sys.exit(f"{i}: licence {lic} not allowed")
    raw = f"/tmp/{i}"; open(raw, "wb").write(A._get(v["url"]).content)
    model = model or WhisperModel("small.en", compute_type="int8", cpu_threads=4)
    segs, _ = model.transcribe(np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", raw, "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], check=True, stdout=subprocess.PIPE).stdout, np.float32), word_timestamps=True, vad_filter=True, beam_size=2)
    rows = [dict(s=round(s.start, 2), e=round(s.end, 2), t=s.text.strip(), w=[[round(w.start, 2), round(w.end, 2), w.word.strip()] for w in s.words]) for s in segs]
    (out / f"{i}.json").write_text(json.dumps(dict(title=p["title"], licence=lic, page=v["descriptionurl"], rows=rows), ensure_ascii=False)); print("SPEECH", i, len(rows))
