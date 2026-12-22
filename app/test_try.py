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
print(f"{len(good) + 1} right answers pass, {len(bad) + 1} wrong ones flagged, 0 false alarms in {n} correct made-up entries")
