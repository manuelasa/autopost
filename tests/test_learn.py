import datetime as dt, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import learn as L

def rows(monkeypatch, groups):
    """groups: [(style, number of posts, metrics)]"""
    made = [(f"reel {i}-{s}", s, m) for s, n, m in groups for i in range(n)]
    monkeypatch.setattr(L, "story", lambda w: (dict(style=w.split("-", 1)[1]), 30))
    return [dict(what=w, at48=m) for w, _, m in made]

GOOD = {"Reach": 50, "Shares": 3, "Avg. Watch Time (sec)": 20}; DULL = {"Reach": 50, "Shares": 0, "Avg. Watch Time (sec)": 5}

def test_winner_needs_proof(monkeypatch):
    r = L.rank(rows(monkeypatch, [("heart", 1, GOOD), ("funny", 6, DULL)]))["reel"]["style"]
    assert r["heart"][2] == "testing"
    r = L.rank(rows(monkeypatch, [("heart", 6, GOOD), ("funny", 6, DULL)]))["reel"]["style"]
    assert r["heart"][2] == "more" and r["funny"][2] == "less"

def test_views_alone_do_not_win():
    assert L.score({"Reach": 50, "Shares": 2}) > L.score({"Reach": 2000})

def test_empty_and_zero(monkeypatch):
    assert L.rank([])["reel"]["posts"] == 0 and "nothing scored yet" in L.page([])
    zero = rows(monkeypatch, [("heart", 6, {"Reach": 0})]); assert L.rank(zero)["reel"]["style"]["heart"][2] == "normal"

def test_three_new_slots_every_day():
    slots = L.CFG["slots"] + L.CFG["reel_slots"]
    for d in range(30): assert sum(L.is_new(dt.date(2027, 1, 1) + dt.timedelta(d), s) for s in slots) == 3

def test_labels():
    ok = dict(labels=dict(topic="tech", style="heart", hook="money"), send_to="a friend who never gives up")
    assert not L.label_problems(ok) and len(L.label_problems({})) == 4 and L.label_problems({**ok, "send_to": "everyone who likes good movies"})

def test_trial_reels(monkeypatch):
    days = [dt.date(2027, 1, 1) + dt.timedelta(d) for d in range(10)]; slots = L.CFG["slots"] + L.CFG["reel_slots"]
    on = lambda rows: [(d, s) for d in days for s in slots if L.trial(d, s, rows)]
    big = [dict(metrics={"Follows": 200})]
    assert not on([]) and not on(big + [dict(metrics={}, trial=True, error="not allowed")])
    assert on(big) and all(s in L.CFG["reel_slots"] and L.is_new(d, s) for d, s in on(big))

def test_refused_trial_posts_normally(monkeypatch):
    import buf; sent = []
    def gql(q, input):
        sent.append("trialReelGraduationStrategy" in input["metadata"]["instagram"])
        return {"createPost": {"message": "no"} if sent[-1] else {"post": {"id": "1"}}}
    monkeypatch.setattr(buf, "gql", gql); monkeypatch.setattr(buf, "upload", lambda f: "a")
    p = buf.create("c", "reel", ["x"], "t", dt.datetime.now(dt.timezone.utc), trial=True)
    assert sent == [True, False] and p == {"id": "1", "trial": False}
