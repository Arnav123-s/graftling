"""Is training worth it? The untrained starting model with a good prompt, simple rules, and our trained child, all through the same app.

PASS MARK, written before the exam was run on the prompts (23 Dec 2026): on exam2 (300 messages) the trained child gets more entries fully right
than the best prompt, luck below 5%. The best prompt is picked on "choose" (450 studied messages). Examples in the prompts come from practice messages.
Second round, same pass mark, written before it ran: a larger ready-made model, Qwen3-0.6B (639 MB against our 145 MB), its prompt picked on "select" (250 studied messages).
Usage: python prompt_test.py UNTRAINED CHILD SERVER select|choose|exam2 KIND [KIND ...]     kinds: child rules zero 4 8 16 32 64 (examples in the prompt)"""
import datetime as dt, json, subprocess, sys, threading, time, urllib.request
from pathlib import Path
import plain_program, task
app = plain_program.app; root, child, server, split = sys.argv[1:5]; kinds = sys.argv[5:]; today = dt.date(2026, 12, 22)
D = task.make(split, 300 if split == "exam2" else 250 if split == "select" else 450, 0); norm = lambda v: " ".join(str(v).split()).casefold()
def day_of(d): return app.check("x " + d, json.dumps({"title": "x", "day": d, "time": ""}), today)["date"]
def shots(k):
    """k practice examples shown as earlier turns of the conversation, each with a different day where possible."""
    pick, used = [], set()
    for x in task.make("phrases", 400, 5):
        key = (x["answer"]["day"] if len(pick) < 9 else x["message"]); half = "with" in x["answer"]["title"]
        if key in used or sum(("with" in p["answer"]["title"]) == half for p in pick) >= (k + 1) // 2: continue
        used.add(key); pick.append(x)
        if len(pick) == k: break
    return "".join(f"<|im_start|>user\n{x['message']}<|im_end|>\n<|im_start|>assistant\n{json.dumps(x['answer'])}<|im_end|>\n" for x in pick)
def run(kind, out):
    if kind == "rules": out[kind] = [dict(ok=task.score(json.dumps(plain_program.solve(x["message"])), x["answer"])[0], marked=False) for x in D]; return
    port = app.free_port(); model = child if kind == "child" else root; extra = "" if kind in ("child", "zero") else shots(int(kind)); cut, tag = "<|im_end|>\n<|im_start|>user\n", "<|im_start|>assistant\n"
    srv = subprocess.Popen([server, "-m", model, "--host", "127.0.0.1", "--port", str(port), "-c", "4096", "-np", "1", "-t", str(max(1, 4 // len(kinds)))], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    def ask(path, body=None):
        if body and extra: h, t = body["prompt"].split(cut, 1); body = {**body, "prompt": h + "<|im_end|>\n" + extra + "<|im_start|>user\n" + t}
        if body and kind != "child" and "qwen3" in Path(model).name: h, t = body["prompt"].rsplit(tag, 1); body = {**body, "prompt": h + tag + "<think>\n\n</think>\n\n" + t}      # Qwen3's own way to answer straight away
        return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"}), timeout=120))
    try:
        for _ in range(240):
            try: ask("/health"); break
            except OSError: time.sleep(.25)
        rows = []
        for x in D:
            r, a = app.answer(x["message"], ask, today), x["answer"]; f = dict(title=norm(r["title"]) == norm(a["title"]), day=r["date"] == day_of(a["day"]), time=r["time"] == a["time"])
            rows.append(dict(ok=all(f.values()), marked=bool(r["doubts"]), **f))
        out[kind] = rows
    finally: srv.terminate()
if __name__ == "__main__":
    out, t0 = {}, time.time(); T = [threading.Thread(target=run, args=(k, out)) for k in kinds]; [t.start() for t in T]; [t.join() for t in T]
    from math import comb
    for k in kinds:
        R = out[k]; print(k, "right", sum(r["ok"] for r in R), "of", len(R), "| wrong and unmarked", sum(not r["ok"] and not r["marked"] for r in R), "|", {f: sum(r[f] for r in R) for f in ("title", "day", "time") if f in R[0]}, end="")
        if k != "child" and "child" in out:
            g, l = (sum(a["ok"] > b["ok"] for a, b in zip(*z)) for z in ((out["child"], R), (R, out["child"]))); n = g + l; print(f" | child fixes {g}, breaks {l}, luck {min(1, 2 * sum(comb(n, i) for i in range(min(g, l) + 1)) / 2 ** n):.2g}", end="")
        print()
    json.dump({k: [dict(r) for r in v] for k, v in out.items()}, open(f"results/prompt-test-{split}{'-qwen3' if 'qwen3' in Path(root).name else ''}.json", "w")); print(round(time.time() - t0), "seconds")
