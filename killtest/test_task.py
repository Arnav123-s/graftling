import json, task
A = {"title": "dinner with Sam", "day": "friday", "time": "19:00"}
J = lambda **k: json.dumps({**A, **k})
right = [J(), "Sure! " + J(), J(title="Dinner with  sam"), J() + "\n" + J(day="monday")]
wrong = [J(title="dinner"), J(day="saturday"), J(time="07:00"), J(time="7pm"), "", "friday 19:00", "{bad json}", "[1]", '{"title": "dinner with Sam"}', J(day=None)]
for t in right: assert task.score(t, A)[0], ("should pass", t)
for t in wrong: assert not task.score(t, A)[0], ("should fail", t)
p, c = task.make("practice", 1000, 0), task.make("check", 100, 0)
assert task.make("practice", 1000, 0) == p and task.make("practice", 1000, 1) != p
P, C = task.SPLITS["practice"], task.SPLITS["check"]
for k in ("acts", "names", "shapes"): assert not set(P[k]) & set(C[k]), k
assert not {x["message"].lower() for x in p} & {x["message"].lower() for x in c}
assert not {x["answer"]["title"] for x in p} & {x["answer"]["title"] for x in c}
# am/pm must be recoverable from the message: explicit, 24h, or a single plausible half-day for that activity
for s in (P, C):
    for a, (lo, hi) in s["acts"].items(): assert (lo < 12) == (hi < 12), a
print(f"scorer: {len(right)}/{len(right)} right accepted, {len(wrong)}/{len(wrong)} wrong rejected; no overlap in {len(p)} practice / {len(c)} check")
for x in p[:3] + c[:3]: print(" ", x["message"], "->", json.dumps(x["answer"]))

for x in p: assert task.score(task.to_json(task.write(x["answer"], "compact"), "compact"), x["answer"])[0]
for t in ["dinner with Sam | friday", "", "dinner with Sam | friday | 7pm", "dinner | friday | 19:00", "a | b | c | d"]: assert not task.score(task.to_json(t, "compact"), A)[0], t
print("short answer language: 1000/1000 survive the round trip, 5/5 broken ones rejected")

v, K = task.make("varied", 1000, 0), task.SPLITS["varied"]
for k in ("acts", "names", "shapes"): assert not {x.lower() for x in K[k]} & {x.lower() for x in C[k]}, k
for a, (lo, hi) in K["acts"].items(): assert (lo < 12) == (hi < 12), a
assert not {x["message"].lower() for x in v} & {x["message"].lower() for x in c} and not {x["answer"]["title"] for x in v} & {x["answer"]["title"] for x in c}
assert not any("thinking" in x or "free" in x for x in K["shapes"])       # do not teach to the test
words = {w for a in C["acts"] for w in a.split()}; assert not [a for a in K["acts"] if words & set(a.split())]
for x in v:
    for f in ("json", "compact"): assert task.score(task.to_json(task.write(x["answer"], f), f), x["answer"])[0]
assert task.make("practice", 1000, 0) == p
U = lambda d: len({x["answer"]["title"] for x in d})
print(f"varied: {len(K['acts'])} activities, {len(K['names'])} names, {len(K['shapes'])} shapes; different titles {U(p)} -> {U(v)}; nothing shared with check")
for x in v[:5]: print("  ", x["message"], "->", task.write(x["answer"], "compact"))
