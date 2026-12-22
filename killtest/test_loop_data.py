"""The loop's practice must share nothing with the messages that judge it, and every made-up answer must be recoverable."""
import hashlib, json, sys; sys.path.insert(0, "../app"); sys.argv = ["x"]
import importlib.util, datetime as dt, task
s = importlib.util.spec_from_file_location("app", "../app/try.py"); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
low = lambda k, f: {x.lower() for x in task.SPLITS[k][f]}
judges = ("check", "fresh", "confirm", "exam")
for p in ("practice", "varied", "wild"):
    for j in judges:
        for f in ("acts", "names", "shapes"): assert not low(p, f) & low(j, f), (p, j, f, low(p, f) & low(j, f))
for i, a in enumerate(judges):
    for b in judges[i + 1:]:
        for f in ("acts", "names", "shapes"): assert not low(a, f) & low(b, f), (a, b, f, low(a, f) & low(b, f))
for k, S in task.SPLITS.items():
    for a, (lo, hi) in S["acts"].items(): assert (lo < 12) == (hi < 12), (k, a)
sets = {"varied": task.make("varied", 500, 11), "wild": task.make("wild", 500, 11), "select": task.make("select", 0, 0), "confirm": task.make("confirm", 200, 0), "exam": task.make("exam", 300, 0)}
for k, D in sets.items():
    bad = [x["message"] for x in D if app.check(x["message"], json.dumps(x["answer"]), dt.date(2026, 12, 22))["doubts"]]; assert not bad, (k, bad[:3])
print("nothing shared between practice and judges |", {k: len(D) for k, D in sets.items()}, "| wild shapes", len(task.SPLITS["wild"]["shapes"]))
print("sealed exam fingerprint", hashlib.sha256(json.dumps(sets["exam"], sort_keys=True).encode()).hexdigest()[:16])
for x in sets["wild"][:6]: print("  wild:", x["message"], "->", task.write(x["answer"], "compact"))
