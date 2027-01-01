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
    import buf
    got = {}
    monkeypatch.setattr(buf, "upload", lambda f: "asset-" + pathlib.Path(f).stem)
    monkeypatch.setattr(buf, "gql", lambda q, **v: got.update(v["input"]) or {"createPost": {"post": {"id": "1", "dueAt": "x"}}})
    due = dt.datetime(2026, 12, 28, 9, 30, tzinfo=A.ZoneInfo("America/New_York"))
    assert A.queue(["01.jpg", "02.jpg"], "cap", True, due)["id"] == "1"
    assert got["dueAt"] == "2026-12-28T14:30:00.000Z" and got["metadata"]["instagram"]["isAiGenerated"]
    assert got["assets"] == [{"image": {"id": "asset-01"}}, {"image": {"id": "asset-02"}}]
    buf.create("c", "reel", ["r.mp4"], "cap", due, cover_ms=900)
    assert got["assets"] == [{"video": {"id": "asset-r", "metadata": {"thumbnailOffset": 900}}}] and got["metadata"]["instagram"]["type"] == "reel"


def test_reel_words_and_rules():
    import guide, reel_make as R
    p = json.load(open(pathlib.Path(__file__).parent.parent / "reels/2026-12-31-1245.json"))
    assert guide.reel_problems(p) == [] and guide.reel_problems(dict(p, cut=[[0, 5]])) and guide.reel_problems(dict(p, sources=["x"]))
    rows = [[10.0, 10.4, "Hello"], [10.5, 10.9, "word."], [20.0, 20.5, "Later"], [30, 31, "never"]]
    said = R.spoken(dict(cut=[[10, 12], [19.5, 21]], fix={"word": "world"}), rows)
    assert [w for _, _, w in said] == ["Hello", "world.", "Later"] and abs(said[2][0] - 2.5) < .01
    assert [g[2] for g in R.groups(said)] == ["Hello world.", "Later"]
    assert R.clash(dict(p), "other.json") == "2026-12-31-1245.json"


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
    A.fresh(dict(p, broke_at="2026-12-30T20:00:00-05:00"), now)  # 23 hours old is fine
    for bad in (dict(p, broke_at="2026-12-30T19:00:00-05:00"), p, dict(p, broke_at="2026-12-31T18:40:00"),
                dict(p, broke_at="2026-12-31T18:40:00-05:00", sources=["a"])):
        with pytest.raises(A.Skip): A.fresh(bad, now)
    with pytest.raises(A.Skip): A.fresh(dict(p, broke_at="2026-12-31T18:40:00-05:00"), now + dt.timedelta(hours=4))


def test_daily_mix(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "ROOT", tmp_path); (tmp_path / "posts").mkdir(); me = tmp_path / "posts/2027-01-02-1957.json"
    def had(*kinds):
        for f in (tmp_path / "posts").glob("*"): f.unlink()
        for n, k in enumerate(kinds): (tmp_path / f"posts/2027-01-02-000{n}.json").write_text(json.dumps(dict(posts=[dict(kind=k, ok=True)])))
    def ok(kind):
        try: A.mix(dict(kind=kind), "2027-01-02", me); return True
        except A.Skip: return False
    had(); assert ok("fact") and ok("roundup") and ok("news")
    had("fact"); assert not ok("fact") and ok("roundup") and ok("news")
    had("fact", "roundup", "roundup"); assert ok("fact") and not ok("roundup")  # never an empty block


def test_twist():
    import guide
    p = json.load(open(pathlib.Path(__file__).parent.parent / "examples/zendaya.json"))["posts"][0]
    for t in (None, dict(p["twist"], type="vibes"), dict(p["twist"], slide=1), dict(p["twist"], slide=10), dict(p["twist"], source="https://x.com")):
        assert any("twist" in x for x in guide.problems(dict(p, twist=t)))


def test_guide():
    import copy, guide
    p = json.load(open(pathlib.Path(__file__).parent.parent / "examples/zendaya.json"))["posts"][0]
    assert guide.problems(p) == []
    for k, v in dict(hashtags=["viral", "a", "b"], caption="Short", slides=p["slides"][:5]).items():
        assert guide.problems(dict(copy.deepcopy(p), **{k: v}))
    assert any("bait" in x for x in guide.problems(dict(p, caption=p["caption"] + " Tag 3 friends below")))


def test_reserve_posts_the_exact_slides(tmp_path, monkeypatch):
    import datetime as dt, json, safety
    from zoneinfo import ZoneInfo
    monkeypatch.setattr(safety, "ROOT", tmp_path)
    monkeypatch.setattr(safety, "CFG", dict(publish=True, timezone="America/New_York", slots=["10:21"], reel_slots=[]))
    (tmp_path / "posts").mkdir(); (tmp_path / "out/x/01").mkdir(parents=True)
    (tmp_path / "posts/x.json").write_text(json.dumps(dict(date="2027-01-05", posts=[dict(slot="10:21", kind="fact")])))
    (tmp_path / "out/x/01/01.jpg").write_bytes(b"seen"); (tmp_path / "out/x/01/caption.txt").write_text("c")
    (tmp_path / "out/x/result.json").write_text(json.dumps([dict(n=1, ok=True, ai=False)]))
    safety.store("posts/x.json")
    class Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None): return cls(2027, 1, 2, 10, 50, tzinfo=tz)
    monkeypatch.setattr(safety.dt, "datetime", Clock); safety.main()
    out = tmp_path / "out/2027-01-02-1021-reserve"; r = json.loads((out / "result.json").read_text())[0]
    assert (tmp_path / r["files"][0]).read_bytes() == b"seen" and (out / "01/caption.txt").exists()
    d = json.loads((tmp_path / "posts/2027-01-02-1021-reserve.json").read_text())
    assert d["date"] == "2027-01-02" and d["posts"][0]["ok"] and not list((tmp_path / "reserve/posts").iterdir())
