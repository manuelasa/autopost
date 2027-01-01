"""Everything that talks to Buffer. Files go straight to Buffer's own storage, then posts attach them by ID."""
import base64, json, mimetypes, os, pathlib, time, datetime as dt
import requests

API, UP = "https://api.buffer.com", "https://uploads.buffer.com/uploads"
CREATE = """mutation($input: CreatePostInput!) { createPost(input: $input) {
  ... on PostActionSuccess { post { id dueAt status } } ... on MutationError { message } } }"""


def _auth(): return {"Authorization": f"Bearer {os.environ['BUFFER_API_KEY']}"}


def gql(q, **v):
    r = requests.post(API, json={"query": q, "variables": v}, headers=_auth(), timeout=90)
    try: j = r.json()
    except ValueError: r.raise_for_status(); raise RuntimeError("Buffer sent no JSON")
    if j.get("errors"): raise RuntimeError("Buffer: " + "; ".join(e.get("message", "?") for e in j["errors"])[:400])
    r.raise_for_status(); return j["data"]


_org = None
def org():
    global _org
    _org = _org or gql("query { account { organizations { id } } }")["account"]["organizations"][0]["id"]; return _org


def upload(path):
    """Send one file and wait until Buffer has processed it. Returns the asset ID."""
    p = pathlib.Path(path); b = lambda s: base64.b64encode(s.encode()).decode()
    if p.stat().st_size > 99e6: raise RuntimeError(f"{p.name} is over 99 MB")
    head = {**_auth(), "Tus-Resumable": "1.0.0", "Content-Type": "application/offset+octet-stream", "Upload-Length": str(p.stat().st_size),
            "Upload-Metadata": f"filename {b(p.name)},organizationId {b(org())},filetype {b(mimetypes.guess_type(p.name)[0])}"}
    for i in range(4):
        r = requests.post(UP, data=p.read_bytes(), headers=head, timeout=300)
        if r.status_code not in (429, 500, 502, 503, 504): break
        time.sleep(int(r.headers.get("Retry-After", 10 * (i + 1))))
    if r.status_code != 201: raise RuntimeError(f"Buffer upload {r.status_code}: {r.text[:300]}")
    a = r.json(); a = a.get("asset") or a.get("data") or a; wait = 5
    while a.get("status") not in ("ready", None):
        if a["status"] == "failed" or wait > 120: raise RuntimeError(f"Buffer could not process {p.name}")
        time.sleep(min(wait, 60)); wait *= 2
        a = gql("query($i: AssetsInput!) { assets(input: $i) { id status } }", i={"organizationId": org(), "ids": [a["id"]]})["assets"][0]
    return a["id"]


def create(channel, kind, files, text, due, ai=False, draft=False, cover_ms=None, trial=False):
    """kind is post or reel. Returns Buffer's post."""
    ids = [upload(f) for f in files]
    assets = [{"video": {"id": ids[0], "metadata": {"thumbnailOffset": int(cover_ms or 0)}}}] if kind == "reel" else [{"image": {"id": i}} for i in ids]
    body = {"channelId": channel, "text": text, "schedulingType": "automatic", "mode": "customScheduled", "aiAssisted": True,
            "dueAt": due.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"), "assets": assets,
            "metadata": {"instagram": {"type": kind, "shouldShareToFeed": True, "isAiGenerated": ai}}}
    if draft: body["saveToDraft"] = True
    if trial: body["metadata"]["instagram"]["trialReelGraduationStrategy"] = "automatic"  # Instagram shows it to followers later if it does well
    try: res = gql(CREATE, input=body)["createPost"]
    except RuntimeError:
        if not trial: raise
        res = {"message": "trial Reel refused"}
    if trial and "post" not in res:  # not allowed yet: post it as a normal Reel so the slot is never empty
        print("trial Reel refused, posting normally:", res.get("message")); trial = False
        del body["metadata"]["instagram"]["trialReelGraduationStrategy"]; res = gql(CREATE, input=body)["createPost"]
    if "post" not in res: raise RuntimeError(f"Buffer refused the post: {res.get('message')}")
    return {**res["post"], "trial": trial}
