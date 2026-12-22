"""Program for day and time, model for the title; use the program's title only if the model broke its copying promise."""
import datetime as dt, json, sys
from math import comb
from collections import Counter
import plain_program as P, task
TUE = dt.date(2026, 12, 22)
def join(x):
    text = x["output"]; flags = P.app.check(x["message"], text, TUE); q = P.solve(x["message"])
    return {**q, "title": q["title"] if "title" in flags["doubts"] else flags["title"]}
def luck(a, b):
    l, g = sum(p > q for p, q in zip(a, b)), sum(p < q for p, q in zip(a, b)); n = l + g
    return f"lost {l}, gained {g}, luck {min(1, 2 * sum(comb(n, i) for i in range(min(l, g) + 1)) / 2 ** n) if n else 1:.4f}"
for pre in ("fresh-", ""):
    S = {}
    for l in ("step200", "varied-original-200"):
        R = [json.loads(x) for x in open(f"results/outputs-{pre}{l}-Q8_0.jsonl", encoding="utf-8")]; S[l] = [x["ok"] for x in R]
        S[l + " + program"] = [task.score(json.dumps(join(x)), x["answer"])[0] for x in R]
        fl = [bool(P.app.check(x["message"], x["output"], TUE)["doubts"]) for x in R]; bad = sum(not x["ok"] for x in R)
        print(f"  {pre or 'studied '}{l}: fields {dict(sum((Counter({k: int(v) for k, v in x['fields'].items()}) for x in R), Counter()))} | promises catch {sum(f and not x['ok'] for f, x in zip(fl, R))}/{bad}, wrongly flag {sum(f and x['ok'] for f, x in zip(fl, R))}/{len(R) - bad}")
    S["program"] = [o for o, _ in P.right(R)]; n = len(R)
    print(f"{pre or 'studied '}({n}):", {k: f"{sum(v)} = {sum(v) / n:.0%}" for k, v in S.items()})
    for a, b in (("step200", "varied-original-200"), ("program", "varied-original-200"), ("varied-original-200", "varied-original-200 + program")): print("   ", a, "->", b, luck(S[a], S[b]))
    if pre:
        for x in [x for x in R if not task.score(json.dumps(join(x)), x["answer"])[0]][:10]: print("      still wrong:", x["message"], "=>", list(join(x).values()))
