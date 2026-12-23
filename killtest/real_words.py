"""How does the app cope with requests written by other people? Uses SLURP (CC BY 4.0, github.com/pswietojanski/slurp), which is not included here.
Usage: python real_words.py SLURP_FOLDER SPLIT MODEL SERVER OUT.jsonl [--sample 200] [--skip 200]
Gentle on purpose: 2 threads at the lowest priority. Answers are saved as they come, so a stopped run can continue.
"Missing" means SLURP's own labels show no date or no time. Titles are only checked for containing the labelled event,
because SLURP doesn't say what a calendar title should be."""
import datetime as dt, importlib.util, json, random, re, subprocess, sys, time, urllib.request
s = importlib.util.spec_from_file_location("app", "../app/try.py"); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
def label(r):
    tok = [t["surface"] for t in r["tokens"]]; g = {}
    for e in r["entities"]: g.setdefault(e["type"], []).append(" ".join(tok[i] for i in e["span"]).lower())
    day = {app.DAY_WORDS.get(re.sub(r"('s| 's)$", "", x)) for x in g.get("date", [])}; clock = [app.times_in(app.digits("at " + x)) for x in g.get("time", [])]
    return dict(event=g.get("event_name", []), missing=[k for k in ("date", "time") if k not in g], day=day.pop() if len(day) == 1 and None not in day else None, clocks=sorted(clock[0]) if len(clock) == 1 else [])
def rows(folder, split):
    seen = {}
    for l in open(f"{folder}/{split}.jsonl", encoding="utf-8"):
        r = json.loads(l)
        if r["intent"] == "calendar_set": seen.setdefault(r["sentence"].strip().lower(), r)
    return [dict(message=r["sentence"].strip(), **label(r)) for r in seen.values()]
if __name__ == "__main__":
    folder, split, model, server, out = sys.argv[1:6]; assert split == "train" or "--open-the-sealed-exam" in sys.argv, "devel and test are sealed"
    D, today, port = rows(folder, split)[:], dt.date(2026, 12, 23), app.free_port()
    if "--sample" in sys.argv: random.Random(0).shuffle(D); k = int(sys.argv[sys.argv.index("--skip") + 1]) if "--skip" in sys.argv else 0; D = D[k:k + int(sys.argv[sys.argv.index("--sample") + 1])]
    try: done = {x["message"]: x for x in map(json.loads, open(out, encoding="utf-8"))}
    except FileNotFoundError: done = {}
    srv = subprocess.Popen([server, "-m", model, "--host", "127.0.0.1", "--port", str(port), "-c", "1024", "-np", "1", "-t", "2"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "IDLE_PRIORITY_CLASS", 0))
    def ask(path, body=None): return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"}), timeout=60))
    try:
        for _ in range(240):
            try: ask("/health"); break
            except OSError: time.sleep(.25)
        for x in D:
            if x["message"] in done: x.update(done[x["message"]]); continue
            x["app"] = app.answer(x["message"], ask, today)
            with open(out, "a", encoding="utf-8") as f: f.write(json.dumps(x) + "\n")
    finally: srv.terminate()
    A = [(x, x["app"]) for x in D]; miss = [(x, r) for x, r in A if x["missing"]]; full = [(x, r) for x, r in A if not x["missing"] and x["day"] and x["clocks"]]
    day = lambda x: app.check("x " + x["day"], json.dumps({"title": "x", "day": x["day"], "time": ""}), today)["date"]
    when = lambda x, r: r["date"] == day(x) and r["time"] in x["clocks"]; has = lambda x, r: all(e in r["title"].lower() for e in x["event"]); good = lambda x, r: when(x, r) and has(x, r)
    invented = lambda x, r: ("date" in x["missing"] and r["date"]) or ("time" in x["missing"] and r["time"])
    print(json.dumps({"requests": len(A), "complete": len(full), "day and time right": sum(when(*z) for z in full), "title has the event": sum(has(*z) for z in full), "all right": sum(good(*z) for z in full), "shown without a warning": sum(not r["doubts"] for _, r in full),
        "of those wrong": sum(not r["doubts"] and not good(x, r) for x, r in full), "something missing": len(miss), "missing part filled in": sum(bool(invented(*z)) for z in miss), "filled in without a warning": sum(bool(invented(x, r)) and not r["doubts"] for x, r in miss), "other wording": len(A) - len(miss) - len(full)}, indent=1))
