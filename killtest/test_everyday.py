"""Everyday practice must share no telling word, activity, name or phrase with any judging message, and every answer must be recoverable."""
import datetime as dt, importlib.util, json, re, everyday, task
s = importlib.util.spec_from_file_location("app", "../app/try.py"); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
W = lambda x: re.findall(r"[a-z]+", x.lower()); J = task.SPLITS; old = {w for k in ("varied", "wild") for a in J[k]["acts"] for w in W(a)}
telling = {w for k in task.JUDGES for a in J[k]["acts"] for w in W(a)} - old; clash = {a: set(W(a)) & telling for a in everyday.ACTS if set(W(a)) & telling}
def three(x): t = W(re.sub(r"\{(\w)\}", r" X\1X ", x)); return {tuple(t[i:i + 3]) for i in range(len(t) - 2) if sum(not re.fullmatch("x[awdt]x", q) for q in t[i:i + 3]) >= 2}
P = {p: three(p) & {q for k in task.JUDGES for x in J[k]["shapes"] for q in three(x)} for p in everyday.SAY}; same = {p: v for p, v in P.items() if v}
new = [a for a in everyday.ACTS if a not in {**J["varied"]["acts"], **J["wild"]["acts"]}]
print("activities", len(everyday.ACTS), "new", len(new), "| phrasings", len(everyday.SAY), "| activity clashes", clash, "| phrase clashes", same)
for p in everyday.SAY: assert p.count("{a}{w}") == 1 and p.count("{d}") == 1 and p.count("{t}") == 1, p
for kind in ("real", "phrases", "both"):
    D = task.make(kind, 3200, 1); f = [(x["message"], x["answer"]) for x in D if app.check(x["message"], json.dumps(x["answer"]), dt.date(2026, 12, 22))["doubts"]]
    print(kind, "titles", len({x["answer"]["title"] for x in D}), "flagged by the app", len(f), f[:3]); [print("   ", x["message"], "->", task.write(x["answer"], "compact")) for x in D[:3]]
    assert not f
assert not clash and not same
