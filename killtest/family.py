"""The self-improving loop: parent -> children -> honest test -> keep a real winner -> repeat. Runs without help.

PASS MARKS, written before the first run (22 Dec 2026), judged once on a sealed exam of 300 messages:
  1. The family improves:      the last family model beats the first parent, luck below 5%.
  2. Family is worth having:   it also beats BOTH rivals given the same training (520 steps), luck below 5%:
       straight   = the first parent simply trained for longer on the same kinds of practice
       best of 9  = nine separate children of the first parent, none building on another
  If 1 passes and 2 fails, keep self-improvement and drop the family tree. If 1 fails, say so.
A child replaces its parent only if it wins on the choosing set AND on a second set (confirm).
Stopping is safe: run it again and it carries on. Nothing is sent anywhere, and the app's model is never replaced."""
import argparse, json, random, shutil, subprocess, sys, time, psutil
from math import comb
from pathlib import Path
import task
p = argparse.ArgumentParser(); p.add_argument("--root", required=True); p.add_argument("--parent", required=True); p.add_argument("--lcpp", required=True); p.add_argument("--work", required=True)
p.add_argument("--name", default="fam"); p.add_argument("--gens", type=int, default=3); p.add_argument("--steps", type=int, default=50); p.add_argument("--own-machine", action="store_true", help="nothing else runs here, such as a rented computer, so never wait"); p.add_argument("--small", action="store_true", help="tiny rehearsal"); a = p.parse_args()
W = Path(a.work) / a.name; W.mkdir(parents=True, exist_ok=True); LOG = W / "log.jsonl"; OUT = Path("outputs-family") / a.name; OUT.mkdir(parents=True, exist_ok=True)
N = dict(select=250, confirm=200, wild=300, exam=300) if not a.small else dict(select=6, confirm=6, wild=6, exam=6); T0 = time.time()
def say(kind, **k):
    r = dict(kind=kind, when=time.strftime("%F %T"), **k); open(LOG, "a", encoding="utf-8").write(json.dumps(r) + "\n"); print(json.dumps(r), flush=True)
def my_turn(calm=40, room=2.0, longest=4 * 3600):
    """Other work on this PC comes first: wait for half a minute of calm (nothing of ours runs during this check).
    After 4 hours carry on anyway, at low priority, but never without memory to spare."""
    t, quiet, told = time.time(), 0, False
    while quiet < 3:
        busy, free = psutil.cpu_percent(10), psutil.virtual_memory().available / 1e9
        quiet = quiet + 1 if free >= room and (busy < calm or time.time() - t > longest) else 0
        if not quiet and not told: say("waiting for other work", busy=busy, free_gb=round(free, 1)); told = True
    if told: say("carrying on", waited_minutes=round((time.time() - t) / 60, 1))
def run(*c):
    if c[0] != "merge.py" and not a.own_machine: my_turn()
    r = subprocess.run([sys.executable, *map(str, c)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode: say("problem", command=str(c[0]), text=(r.stdout + r.stderr)[-600:]); sys.exit(1)
    return r.stdout
def power():
    try: b = psutil.sensors_battery()
    except (AttributeError, OSError): b = None          # a computer without a battery
    return b is None or (b.power_plugged and b.percent >= 15)
def grow(name, start, data, lr, seed, steps):
    out = W / name; done = out / f"step-{steps}"
    if (done / "adapter_model.safetensors").is_file(): return done
    for _ in range(200):
        while not power(): time.sleep(60)
        t = run("train.py", "--model", a.root, "--start", start, "--data", data, "--n", steps * 8, "--epochs", 1, "--lr", lr, "--seed", seed, "--out", out, "--max-seconds", 6 * 3600)
        if '"why": "finished"' in t: say("grown", child=name, start=Path(start).parent.name, data=Path(str(data)).stem, lr=lr, seed=seed, steps=steps); return done
        if "battery" not in t: say("problem", child=name, text=t[-500:]); sys.exit(1)
        time.sleep(60)
    sys.exit("power never came back")
def score(name, child, data, seed=0):
    f = OUT / f"{name}-{data}-{seed}.jsonl"
    if not f.is_file():
        gguf = W / f"{name}-Q8_0.gguf"; new = not gguf.is_file(); m = W / f"{name}-merged"
        if new: run("merge.py", a.root, child, m)
        run("shrink_and_test.py", "--model", m if new else a.root, "--lcpp", a.lcpp, "--work", W, "--label", name, "--data", data, "--n", N[data], "--seed", seed, "--reuse")
        shutil.move(f"outputs-{data}-{name}-Q8_0.jsonl", f)
        if new: shutil.rmtree(m); (W / f"{name}-f16.gguf").unlink(missing_ok=True)      # only big files this loop just made
    R = [json.loads(x) for x in open(f, encoding="utf-8")]; return R
def right(R): return sum(x["ok"] for x in R)
def luck(A, B):
    l, g = sum(x["ok"] > y["ok"] for x, y in zip(A, B)), sum(x["ok"] < y["ok"] for x, y in zip(A, B)); n = l + g
    return dict(lost=l, gained=g, luck=round(min(1, 2 * sum(comb(n, i) for i in range(min(l, g) + 1)) / 2 ** n), 4) if n else 1.0)
def mistakes(name, child, g):
    """Practice made of the parent's own mistakes, topped up with new messages."""
    f = W / f"hard-{g}.json"
    if not f.is_file():
        R = score(name, child, "wild", 100 + g); bad = [{"message": x["message"], "answer": x["answer"]} for x in R if not x["ok"]]; n = a.steps * 8
        hard = (bad * 4)[:n // 2]; json.dump(hard + task.make("wild", n - len(hard), 200 + g), open(f, "w", encoding="utf-8")); say("mistakes found", parent=name, of=len(R), wrong=len(bad), used=len(hard))
    return f
def litter(tag, parent, child, g, lrs, batch):
    kids = {}
    for i, (data, lr) in enumerate(zip(("varied", "wild", mistakes(parent, child, g)), lrs)): n = f"{tag}-{'abc'[i]}"; kids[n] = grow(n, child, data, lr, 1000 * batch + 10 * i, a.steps)
    return kids
rnd = random.Random(7); LR = [2e-4, 5e-4, 1e-3]
first = Path(a.parent); parent, child, tree = "parent0", first, []
for g in range(1, a.gens + 1):
    kids = litter(f"g{g}", parent, child, g, [5e-4] * 3 if g == 1 else [rnd.choice(LR) for _ in range(3)], g); S = {n: right(score(n, c, "select")) for n, c in kids.items()}
    if g == 1: g1 = kids
    base = right(score(parent, child, "select")); best = max(S, key=S.get); ok = S[best] > base
    if ok: c0, c1 = right(score(parent, child, "confirm")), right(score(best, kids[best], "confirm")); ok = c1 > c0
    else: c0 = c1 = None
    tree.append(best if ok else None); say("generation", number=g, parent=parent, parent_right=base, children=S, best=best, confirm=[c0, c1], kept="child" if ok else "parent")
    if ok: parent, child = best, kids[best]
say("family done", tree=tree, final=parent, minutes=round((time.time() - T0) / 60, 1))
total = a.gens * 3 * a.steps + (70 if not a.small else 0)
straight = grow("straight", first, "mixed", 5e-4, 77, total)
solo = dict(g1)
for k in range(1, a.gens): solo |= {n: c for n, c in litter(f"solo{k}", "parent0", first, 1, [rnd.choice(LR) for _ in range(3)], 50 + k).items()}
S = {n: right(score(n, c, "select")) for n, c in solo.items()}; b9 = max(S, key=S.get)
if S[b9] <= right(score("parent0", first, "select")): b9, solo["parent0"] = "parent0", first
say("best of separate children", scores=S, best=b9)
final = "exam" if not a.small else "confirm"      # a rehearsal must never open the sealed exam
E = {"first parent": score("parent0", first, final), "family": score(parent, child, final), "straight": score("straight", straight, final), "best of 9": score(b9, solo[b9], final)}
say("SEALED EXAM" if not a.small else "rehearsal result", of=N["exam"], right={k: right(v) for k, v in E.items()}, family_vs={k: luck(v, E["family"]) for k, v in E.items() if k != "family"}, straight_vs_parent=luck(E["first parent"], E["straight"]), minutes=round((time.time() - T0) / 60, 1))
