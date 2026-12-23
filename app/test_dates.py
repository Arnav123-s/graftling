"""Dates people write or say. Run: python test_dates.py"""
import datetime as dt, importlib.util, sys
from pathlib import Path
s = importlib.util.spec_from_file_location("app", Path(__file__).with_name("try.py")); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
WED = dt.date(2026, 12, 23); bad = []
def look(m, today=WED): new, f = app.read_dates(m, today, app.DAY_WORDS); return new, (f["date"], f["unsure"], f["repeat"]) if f else None
def want(m, text, date="", unsure=False, repeat="", today=WED):
    got = look(m, today)
    if got != (text, (date, unsure, repeat)): bad.append((m, got, "wanted", (text, (date, unsure, repeat))))
for d in ("march fifth", "march five", "march the fifth", "fifth march", "fifth of march", "the fifth of march", "March 5", "march 5th", "5 march", "5th of March", "mar 5", "5 Mar", "2027-03-05", "march fifth two thousand and twenty seven", "5 march 2027", "march fifth twenty twenty seven"):
    want(f"book club {d} at 6pm", "book club friday at 6pm", "2027-03-05")
want("gym on march twenty seven at noon", "gym on friday at noon", "2027-03-27"); want("gym on twenty two june", "gym on friday", "2027-06-22"); want("gym october thirty first", "gym friday", "2027-10-31", True)   # ten months off: ask
want("party 25/12 8pm", "party friday 8pm", "2026-12-25"); want("party 3/5 8pm", "party friday 8pm", "2027-05-03", True); want("party wed 3/5 8pm", "party wed 8pm", "2027-05-03", True)
want("party mon 3/5 8pm", "party mon 8pm", "2027-05-03")                       # the weekday settles which number is the month
want("dentist on the thirteenth at 2pm", "dentist friday at 2pm", "2027-01-13"); want("dentist the 24th", "dentist friday", "2026-12-24"); want("dentist on the thirty first", "dentist friday", "2026-12-31")
want("rent first of next month", "rent friday", "2027-01-01"); want("dentist tuesday the twenty ninth 3pm", "dentist tuesday 3pm", "2026-12-29"); want("dentist friday the 29th 3pm", "dentist friday 3pm", "2027-01-29")
want("dentist monday the 29th 3pm", "dentist monday 3pm", "2026-12-29", True); want("dentist friday march fifth 3pm", "dentist friday 3pm", "2027-03-05"); want("dentist monday march fifth 3pm", "dentist monday 3pm", "2027-03-05", True)
want("lunch the day after tomorrow at 1pm", "lunch friday at 1pm", "2026-12-25"); want("lunch in two days at 1pm", "lunch friday at 1pm", "2026-12-25"); want("lunch 3 weeks from now", "lunch friday", "2027-01-13"); want("lunch in a week", "lunch friday", "2026-12-30")
want("gym next friday 6pm", "gym friday 6pm", "2027-01-01", True); want("gym next monday 6pm", "gym monday 6pm", "2026-12-28"); want("gym next wed 6pm", "gym wed 6pm", "2026-12-30"); want("gym friday next week 6pm", "gym friday 6pm", "2027-01-01"); want("gym next week on friday", "gym friday", "2027-01-01")
want("gym every three weeks from friday 6pm", "gym every three weeks from friday 6pm", unsure=True); want("gym on the thirteenth 3pm", "gym friday 3pm", "2027-01-13"); want("gym on 13th 3pm", "gym friday 3pm", "2027-01-13")
want("gym every tuesday 6pm", "gym tuesday 6pm", repeat="weekly"); want("gym on Tuesdays 6pm", "gym on Tuesday 6pm", repeat="weekly"); want("gym every other fri 6pm", "gym fri 6pm", repeat="fortnightly"); want("gym every day 6pm", "gym 6pm", repeat="daily"); want("gym everyday 6pm", "gym 6pm", repeat="daily")
want("gym every weekday 6pm", "gym 6pm", repeat="weekdays"); want("rent every month on the fifteenth", "rent friday", "2027-01-15", repeat="monthly"); want("anniversary every march fifth", "anniversary friday", "2027-03-05", repeat="yearly")
want("pay by march fifth", "pay by friday", "2027-03-05", True); want("trip march fifth to march seventh", "trip friday to", "2027-03-05", True); want("gym february 29", "gym friday", "2028-02-29", True); want("gym march fifth two thousand and seventeen", "gym friday", "2017-03-05", True)
want("exam twenty one january two thousand and twenty seven", "exam friday", "2027-01-21"); want("exam thirty first of march twenty twenty seven", "exam friday", "2027-03-31")
want("rent on the fifteenth of every month", "rent on friday", "2027-01-15", repeat="monthly"); want("rent every first of the month", "rent friday", "2027-01-01", repeat="monthly")
want("move mondays meeting", "move monday meeting"); want("gym mondays at 6pm", "gym monday at 6pm", repeat="weekly"); want("call the night before march fifth", "call the night before friday", "2027-03-05", True)
want("put me in on march fifth friday", "put me in friday", "2027-03-05")
for m, ends in [("gym every friday until march fifth", True), ("yoga for the next three sundays", True), ("yoga every friday in april", True), ("for the next three sundays remind me of yoga", True), ("pills every day this week", True), ("gym every friday 6pm", False)]:
    f = app.read_dates(m, WED, app.DAY_WORDS)[1]
    if f["ends"] != ends or not f["repeat"]: bad.append((m, f))
want("gym friday until march fifth 6pm", "gym friday until 6pm", unsure=True)
want("pills daily at 9am", "pills at 9am", repeat="daily"); want("club every second friday of the month 6pm", "club friday of the month 6pm", unsure=True, repeat="fortnightly")
# not dates: left exactly as written
for m in ("lunch with june 5pm fri", "call april at 3pm mon", "it may be 7 on friday", "gym this saturday 6pm", "7 may be better fri", "3:30 may work on friday", "fifteenth birthday party sat 7pm", "second interview thu 2pm", "remind me two days before", "support 24/7 rota mon 9am", "1/2 day off fri 9am", "gym mon or tue 6pm",
          "friday's party 8pm", "meet in march two thirty pm", "meet on the third floor fri 2pm", "gym february 30", "exam march twenty ten am", "sale one month and two days from now", "sun cream shopping sat 10am", "dinner w/ Sam fri 7ish"):
    if look(m) != (m, None): bad.append((m, look(m), "should be left alone"))
n = 0
for split in list(app.task.SPLITS) + ["phrases"]:
    for x in app.task.make(split, 500, 7):
        n += 1
        if look(x["message"]) != (x["message"], None): bad.append((split, x["message"], look(x["message"])))
# through the whole app: the model only ever sees day words, and its other mistakes are still caught
def run(m, reply):
    seen = []; r = app.answer(m, lambda p, b: (seen.append(b["prompt"]), {"content": reply})[1], WED); return r, seen[0]
r, seen = run("book club march fifth at six pm", '{"title": "book club", "day": "friday", "time": "18:00"}')
if (r["date"], r["time"], r["doubts"], r["missing"], r["repeat"]) != ("2027-03-05", "18:00", [], [], "") or "march" in seen: bad.append(r)
r, _ = run("gym every tuesday at seven", '{"title": "gym", "day": "tuesday", "time": "19:00"}')
if (r["date"], r["doubts"], r["repeat"], r["guessed_half"]) != ("2026-12-29", [], "weekly", True): bad.append(r)
r, _ = run("gym next friday 6pm", '{"title": "gym", "day": "friday", "time": "18:00"}')
if (r["date"], r["doubts"]) != ("2027-01-01", ["day"]): bad.append(r)
for b in bad: print("WRONG", b)
print(f"{n} made-up messages without dates checked for being left alone; {len(bad)} problems"); sys.exit(bool(bad))
