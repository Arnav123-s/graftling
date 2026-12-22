"""Does letting a flagged title be rewritten with only the message's own words help? Uses the app's own code.

PASS MARKS, written before the unused messages were opened (22 Dec 2026):
  1. More entries fully right than before, luck below 5%.
  2. No entry that was right becomes wrong.
  3. Wrong entries shown without "please check" do not increase.
Later runs reuse this script with a label, and compare_v2.py holds their pass marks.
Usage: python copy_words.py MODEL SERVER select 0     (already studied, for building)
       python copy_words.py MODEL SERVER confirm 1    (200 unused messages, judged once)"""
import datetime as dt, importlib.util, json, subprocess, sys, time, urllib.request
from math import comb
import task
s = importlib.util.spec_from_file_location("app", "../app/try.py"); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
model, server, split, seed = sys.argv[1:5]; label = sys.argv[5] + "-" if len(sys.argv) > 5 else ""; port = app.free_port(); today = dt.date(2026, 12, 22); D = task.make(split, 300 if split == "exam2" else 200, int(seed))
srv = subprocess.Popen([server, "-m", model, "--host", "127.0.0.1", "--port", str(port), "-c", "1024", "-np", "1", "-t", "6"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0))
def ask(path, body=None): return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"}), timeout=60))
rows, t0 = [], time.time()
try:
    for _ in range(240):
        try: ask("/health"); break
        except OSError: time.sleep(.25)
    for x in D:
        seen = []; keep = lambda p, b: seen.append(ask(p, b)["content"]) or {"content": seen[-1]}
        new = app.answer(x["message"], keep, today); old = app.check(x["message"], seen[0], today)
        ok0, f = task.score(seen[0], x["answer"]); norm = lambda v: " ".join(v.split()).casefold()
        ok1 = ok0 if len(seen) == 1 else f["day"] and f["time"] and norm(new["title"]) == norm(x["answer"]["title"])
        rows.append(dict(message=x["message"], want=x["answer"]["title"], old=old["title"], new=new["title"], ok_before=ok0, ok_after=ok1, flagged_before=bool(old["doubts"]), flagged_after=bool(new["doubts"]), rewritten=len(seen) > 1))
finally: srv.terminate()
g, l = sum(r["ok_after"] > r["ok_before"] for r in rows), sum(r["ok_after"] < r["ok_before"] for r in rows); n = g + l; luck = min(1, 2 * sum(comb(n, i) for i in range(min(g, l) + 1)) / 2 ** n) if n else 1
silent = [sum(not r["ok_" + k] and not r["flagged_" + k] for r in rows) for k in ("before", "after")]
print(json.dumps(dict(label=label.strip("-"), split=split, seed=int(seed), of=len(rows), right_before=sum(r["ok_before"] for r in rows), right_after=sum(r["ok_after"] for r in rows), rewritten=sum(r["rewritten"] for r in rows), gained=g, lost=l, luck=round(luck, 5), silent_wrong_before=silent[0], silent_wrong_after=silent[1], seconds=round(time.time() - t0))))
print("PASS" if g > l and luck < .05 and l == 0 and silent[1] <= silent[0] else "FAIL")
open(f"results/copy-words-{label}{split}-{seed}.jsonl", "w", encoding="utf-8").write("\n".join(json.dumps(r) for r in rows))
for r in rows:
    if r["rewritten"] and split == "select": print(" ", "fixed" if r["ok_after"] else "still wrong", "|", r["message"], "|", r["old"], "->", r["new"])
