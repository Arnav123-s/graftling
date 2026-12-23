"""Checks the promises: right answers must pass, wrong ones must be flagged. Run: python test_try.py"""
import datetime as dt, importlib.util, json
from pathlib import Path
s = importlib.util.spec_from_file_location("app", Path(__file__).with_name("try.py")); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
TUE = dt.date(2026, 12, 22); go = lambda m, t, d, c: app.check(m, json.dumps({"title": t, "day": d, "time": c}), TUE)
r = go("dinner w/ Sam fri 7ish", "dinner with Sam", "friday", "19:00"); assert (r["date"], r["doubts"], r["guessed_half"]) == ("2026-12-25", [], True), r
bad = [("team standup tomorrow 9am", "team standup", "tomorrow", "21:00", ["time"]), ("hi how are you", "hi", "today", "13:00", ["day", "time"]),
       ("supper thu 20:00", "thunderstorm", "thursday", "20:00", ["title"]), ("supper thu 20:00", "supper", "friday", "20:00", ["day"]), ("tennis thu 3:15", "tennis", "thursday", "3:15", ["time"]),
       ("gym mon 7:30", "gym", "monday", "19:00", ["time"]), ("gym mon 07:30", "gym", "monday", "19:30", ["time"]), ("gym mon or tue 6pm", "gym", "monday", "18:00", ["day"]), ("gym mon 6pm", "", "monday", "18:00", ["title"])]
for m, t, d, c, want in bad: assert go(m, t, d, c)["doubts"] == want, (m, go(m, t, d, c))
good = [("standup tomorrow 9am", "standup", "tomorrow", "09:00"), ("lunch wed noon", "lunch", "wednesday", "12:00"), ("gym mon 12am", "gym", "monday", "00:00"), ("gym mon 12pm", "gym", "monday", "12:00"), ("café w/ Zoë fri 9 p.m.", "café with Zoë", "friday", "21:00")]
for x in good: assert go(*x)["doubts"] == [], (x, go(*x))
assert app.check("gym mon 6pm", "I am an AI", TUE)["doubts"] == ["title", "day", "time"]
n = 0
for split in ("practice", "varied", "check"):
    for x in app.task.make(split, 500, 7): a = x["answer"]; n += 1; assert go(x["message"], a["title"], a["day"], a["time"])["doubts"] == [], x
# a made-up title word gets one rewrite, which stays marked; a clean answer is asked only once
def fake(*replies):
    calls = []; it = iter(replies)
    def ask(path, body): calls.append(body); return {"content": next(it)}
    return ask, calls
ask, calls = fake('{"title": "chemurgy", "day": "friday", "time": "14:00"}', 'chemistry revision"'); r = app.answer("chemistry revision fri 2pm", ask, TUE)
assert (r["title"], r["doubts"], r["time"], len(calls)) == ("chemistry revision", ["title"], "14:00", 2) and '"Chemistry"' in calls[1]["grammar"] and "chemurgy" not in calls[1]["grammar"], r
g = app.title_rules("hi, dentist fri 5:15pm w/ Zoë (café)"); assert "5" not in g.replace("w5", "") and '"fri"' not in g and 'w1 ::= ("dentist" | "Dentist") ("\\"" | " " w2)' in g and 'w3 ::= ("Zoë" | "zoë") ("\\"")' in g, g
assert app.title_rules("fri 5pm") == "" and app.title_rules("???") == ""
ask, calls = fake('{"title": "gym", "day": "monday", "time": "18:00"}'); assert app.answer("gym mon 6pm", ask, TUE)["doubts"] == [] and len(calls) == 1
# spoken times are read as digits, and ordinary number words are left alone
for m, want in [("meeting at two thirty pm on friday", "meeting at 2:30 pm on friday"), ("call at six hundred pm", "call at 6 pm"), ("lunch at three hundred and thirty pm", "lunch at 3:30 pm"), ("one meeting at ten o'clock", "one meeting at 10"),
                ("gym at seven tomorrow", "gym at 7 tomorrow"), ("gym friday at seven", "gym friday at 7"), ("call at one of the shops", None), ("meet at seven dials friday 6pm", None), ("remind me two days before", None), ("buy six eggs friday", None)]:
    assert app.digits(m) == (want or m), (m, app.digits(m))
# a day or time nobody gave is left blank, never invented; one clearly stated is used even if the model slips
def say(m, t, d, c): ask, _ = fake(json.dumps({"title": t, "day": d, "time": c}), t + '"'); return app.answer(m, ask, TUE)
r = say("add yoga for friday", "yoga", "friday", "14:00"); assert (r["date"], r["time"], r["missing"], r["doubts"]) == ("2026-12-25", "", ["time"], ["time"]), r
r = say("set an event", "event", "tuesday", "14:00"); assert (r["date"], r["time"], r["missing"]) == ("", "", ["day", "time"]), r
r = say("sally's party saturday at ten pm", "party", "saturday", "10:00"); assert (r["time"], r["missing"], r["doubts"]) == ("22:00", [], ["time"]), r
r = say("gym monday 6pm", "gym", "friday", "18:00"); assert (r["date"], r["doubts"]) == ("2026-12-28", ["day"]), r
r = say("gym mon or tue 6pm", "gym", "monday", "18:00"); assert (r["date"], r["missing"], r["doubts"]) == ("2026-12-28", [], ["day"]), r
print(f"{len(good) + 1} right answers pass, {len(bad) + 1} wrong ones flagged, 0 false alarms in {n} correct made-up entries")
