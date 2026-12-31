import io, sys, pathlib, json, datetime as dt, pytest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import autopost as A
from PIL import Image
import numpy as np
import look

@pytest.fixture(autouse=True)
def _no_model(monkeypatch):
    monkeypatch.setattr(look, "cutout", lambda im: np.pad(np.ones((im.height - 40, im.width - 40), np.float32), 20))

def page(i, title, lic="CC BY-SA 2.0", artist="<a href='x'>Jane Doe</a>", year="2024", url="https://creativecommons.org/licenses/by-sa/2.0"):
    return dict(pageid=i, title="File:" + title, imageinfo=[dict(width=2000, height=3000, url="u", thumburl="t",
        extmetadata={k: {"value": v} for k, v in dict(LicenseShortName=lic, Artist=artist, DateTimeOriginal=year, LicenseUrl=url).items()})])

class R:
    def __init__(s, j=None, c=b""): s.j, s.content = j, c
    def json(s): return s.j

def fake(pages):
    b = io.BytesIO(); Image.effect_noise((1500, 2100), 90).convert("RGB").save(b, "JPEG")
    def get(url, **k):
        if "wikidata" in url: return R({"search": [{"id": "Q1"}]})
        if "api.php" in url: return R({"query": {"pages": {str(p["pageid"]): p for p in pages}}})
        return R(c=b.getvalue())
    return get

def test_only_safe_photos(monkeypatch):
    ps = [page(1, "Alex Star 2024.jpg"), page(2, "Alex Star nc.jpg", "CC BY-NC 2.0"), page(3, "Mercedes van.jpg"),
          page(4, "Alex Star wax figure.jpg"), page(5, "Alex Star old.jpg", year="2009"), page(6, "Alex Star x.jpg", artist=""),
          page(7, "Alex Star nd.jpg", "CC BY-ND 2.0"), page(8, "Alex Star GFDL.jpg", "GFDL"), page(9, "Alex Star fair.jpg", "Fair use")]
    monkeypatch.setattr(A, "_get", fake(ps))
    assert [c["id"] for c in A.candidates("Alex Star", True)] == [1, 5]

def test_jr_name(monkeypatch):
    monkeypatch.setattr(A, "_get", fake([page(1, "Alex Star, Jr. 2019.jpg")]))
    assert A.candidates("Alex Star Jr.", True)

def post(**k):
    return dict(dict(slot="09:30", caption="c", hashtags=["a"], sources=["x", "y"],
        slides=[dict(text="A bold headline here", photo={"person": "Alex Star"}), dict(text="Two", photo={"thing": "Star car"})]), **k)

def test_credit_in_caption_and_no_repeat(monkeypatch, tmp_path):
    monkeypatch.setattr(A, "_get", fake([page(1, "Alex Star.jpg"), page(2, "Star car.jpg")]))
    monkeypatch.setattr(A, "face_box", lambda i: [500, 500, 450, 450])
    used = {}; files, cap, ai = A.build(post(), tmp_path, used)
    assert Image.open(files[0]).size == (1080, 1440) and not ai and len(used) == 2
    for s in ("Jane Doe", "CC BY-SA 2.0", "creativecommons.org/licenses/by-sa/2.0", "curid=1", "all edited", "same licence"): assert s in cap
    with pytest.raises(A.Skip): A.build(post(), tmp_path, used)

def test_no_face_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(A, "_get", fake([page(1, "Alex Star.jpg")]))
    with pytest.raises(A.Skip): A.build(post(), tmp_path, {})

@pytest.mark.parametrize("bad", [dict(sponsored=True), dict(sources=["x"]), dict(hashtags=list("abcdef"))])
def test_rules(bad):
    with pytest.raises(A.Skip): A.check(post(**bad))

def test_buffer_request(monkeypatch):
    for k, v in dict(GITHUB_REPOSITORY="o/r", MEDIA_SHA="abc", BUFFER_CHANNEL_ID="ch", BUFFER_API_KEY="k").items(): monkeypatch.setenv(k, v)
    got = {}
    class P:
        def raise_for_status(s): pass
        def json(s): return {"data": {"createPost": {"post": {"id": "1", "dueAt": "x"}}}}
    monkeypatch.setattr(A.requests, "post", lambda u, **k: got.update(k["json"]["variables"]["input"]) or P())
    A.queue([A.ROOT / "out/d/01/01.jpg"], "cap", True, dt.datetime(2026, 12, 28, 9, 30, tzinfo=A.ZoneInfo("America/New_York")))
    assert got["dueAt"] == "2026-12-28T14:30:00.000Z" and got["metadata"]["instagram"]["isAiGenerated"]
    assert got["assets"][0]["image"]["url"] == "https://raw.githubusercontent.com/o/r/abc/out/d/01/01.jpg"


def test_empty_search_is_retried(monkeypatch):
    import autopost as a
    answers = [[], [], [{"pageid": 1, "imageinfo": [{}]}]]
    monkeypatch.setattr(a, "_search_once", lambda q, w: answers.pop(0)); monkeypatch.setattr(a.time, "sleep", lambda s: None)
    assert len(a._search("x")) == 1


def test_blurry_photo_is_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(A, "_get", fake([page(1, "Alex Star.jpg")])); monkeypatch.setattr(A, "face_box", lambda i: [500, 500, 450, 450])
    monkeypatch.setattr(A, "sharp", lambda *a: 1.0)
    with pytest.raises(A.Skip): A.build(post(), tmp_path, {})

def test_cover_panels_share_credit(monkeypatch, tmp_path):
    monkeypatch.setattr(A, "_get", fake([page(1, "Alex Star.jpg"), page(2, "Star car.jpg")])); monkeypatch.setattr(A, "face_box", lambda i: [500, 500, 450, 450])
    p = post(); p["slides"][0]["photo"]["panels"] = [{"thing": "Star car"}]
    _, cap, _ = A.build(p, tmp_path, {}); assert "1, 2. Jane Doe" in cap


def test_fresh_block_rule():
    import datetime as dt
    now = dt.datetime.fromisoformat("2026-12-31T19:20:00-05:00")
    p = dict(sources=["a", "b"], block_end="2026-12-31T19:12:00-05:00")
    A.fresh(dict(p, broke_at="2026-12-31T18:40:00-05:00"), now)
    for bad in (dict(p, broke_at="2026-12-31T14:00:00-05:00"), p, dict(p, broke_at="2026-12-31T18:40:00"),
                dict(p, broke_at="2026-12-31T18:40:00-05:00", sources=["a"])):
        with pytest.raises(A.Skip): A.fresh(bad, now)
    with pytest.raises(A.Skip): A.fresh(dict(p, broke_at="2026-12-31T18:40:00-05:00"), now + dt.timedelta(hours=4))


def test_guide():
    import copy, guide
    p = json.load(open(pathlib.Path(__file__).parent.parent / "examples/zendaya.json"))["posts"][0]
    assert guide.problems(p) == []
    for k, v in dict(hashtags=["viral", "a", "b"], caption="Short", slides=p["slides"][:5]).items():
        assert guide.problems(dict(copy.deepcopy(p), **{k: v}))
    assert any("bait" in x for x in guide.problems(dict(p, caption=p["caption"] + " Tag 3 friends below")))
