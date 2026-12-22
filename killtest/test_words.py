"""Many-words practice: nothing shared with any judging message, every answer recoverable, every time unambiguous for made-up titles."""
import datetime as dt, hashlib, importlib.util, json, re, sys, task
s = importlib.util.spec_from_file_location("app", "../app/try.py"); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
task.use_words(sys.argv[1]); D = task.make("words", 3200, 0); low = lambda x: x.lower()
acts = {low(a) for k in task.JUDGES for a in task.SPLITS[k]["acts"]}; names = {low(a) for k in task.JUDGES for a in task.SPLITS[k]["names"]}
shapes = {x for k in task.JUDGES for x in task.SPLITS[k]["shapes"]}; assert not shapes & set(task._FRAME) and not shapes & {a + c for a in task._ASIDE for c in task._CORE + task._FRAME}
for x in D:
    t = low(x["answer"]["title"]); assert t.split(" with ")[0] not in acts and t.split(" with ")[-1] not in names, x
bad = [(x["message"], x["answer"], app.check(x["message"], json.dumps(x["answer"]), dt.date(2026, 12, 22))["doubts"]) for x in D if app.check(x["message"], json.dumps(x["answer"]), dt.date(2026, 12, 22))["doubts"]]
print("words", len(task.WORDS), "| different titles", len({x["answer"]["title"] for x in D}), "of", len(D), "| flagged by the app's own checks", len(bad), bad[:4])
E2 = task.make("exam2", 300, 0); print("exam2 fingerprint", hashlib.sha256(json.dumps(E2, sort_keys=True).encode()).hexdigest()[:16], "| flagged", sum(bool(app.check(x["message"], json.dumps(x["answer"]), dt.date(2026, 12, 22))["doubts"]) for x in E2))
for x in D[:7]: print("  ", x["message"], "->", task.write(x["answer"], "compact"))
