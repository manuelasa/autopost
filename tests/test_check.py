import datetime as dt, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import check as C, learn as L

def test_verdicts():
    v = lambda new, old=[], age=40: C.verdict(new, old, age)[0]
    assert v([50] * 19) == "TOO EARLY"
    assert v([50] * 30, age=16) == "WATCH" and v([50] * 30) == "CHANGE" and v([50] * 30 + [499]) == "CHANGE"
    assert v([50] * 30 + [5_000] * 2) == "KEEP" and v([50] * 30 + [5_000] * 3) == "DO MORE"
    assert v([110] * 15 + [600], [100] * 15) == "FIX" and v([120] * 15 + [600], [100] * 15) == "KEEP"

def test_report_never_invents_followers():
    day = dt.date(2027, 2, 1); rows = [dict(what=f"carousel x{i}", sent="2027-01-25T10:00:00Z", at48={"Reach": 40}, error=None) for i in range(25)]
    out = C.report(rows, day); assert "carousels: CHANGE" in out and "series reels: TOO EARLY" in out and "UNKNOWN" in out
    assert "320 by" not in C.report(rows, day, 320) and "10.0 a day" in C.report(rows, day, 320)
    assert "TOO EARLY" in C.report([], day)

def test_series_slots():
    n = L.CFG["series_per_day"]; seen = set()
    for d in range(1, 31):
        day = dt.date(2027, 1, 1) + dt.timedelta(d); on = [s for s in L.CFG["reel_slots"] if L.is_series(day, s)]; seen |= set(on); assert len(on) == n
    assert seen == set(L.CFG["reel_slots"]) and not any(L.is_series(dt.date(2027, 1, 1), s) for s in L.CFG["reel_slots"])
