"""Run the whole loop with pretend models whose true quality we choose, to check it judges fairly. Takes seconds."""
import contextlib, io, json, random, sys, tempfile
from pathlib import Path
import task
src = open("family.py", encoding="utf-8").read(); CACHE = {}
make = task.make; task.make = lambda s, n, seed: CACHE.setdefault((s, n, seed), make(s, n, seed))
def play(gain, seed, gens=3):
    """gain = how much a child truly gains over its parent, on average."""
    T = Path(tempfile.mkdtemp()); rnd = random.Random(seed); true, runs = {"parent0": .79}, []
    def fake(*c):
        c = list(map(str, c)); o = dict(zip(c[1::2], c[2::2]))
        if c[0] == "train.py":
            out = Path(o["--out"]); src_ = Path(o["--start"]).parent.name; src_ = src_ if src_ in true else "parent0"; steps = int(o["--n"]) // 8
            true[out.name] = min(.99, true[src_] + rnd.gauss(gain, .02)); d = out / f"step-{steps}"; d.mkdir(parents=True); (d / "adapter_model.safetensors").touch(); runs.append((out.name, src_, o["--seed"], o["--data"], steps)); return '"why": "finished"'
        if c[0] == "merge.py": Path(c[3]).mkdir(parents=True); return ""
        n, lab, data = int(o["--n"]), o["--label"], o["--data"]; (Path(o["--work"]) / f"{lab}-Q8_0.gguf").touch(); (Path(o["--work"]) / f"{lab}-f16.gguf").touch()
        Path(f"outputs-{data}-{lab}-Q8_0.jsonl").write_text("\n".join(json.dumps({**x, "ok": rnd.random() < true[lab]}) for x in task.make(data, n, int(o["--seed"]))), encoding="utf-8"); return ""
    code = src.replace("def grow(", "run = FAKE\npower = lambda: True\ndef grow(", 1).replace('Path("outputs-family")', f'Path(r"{T}") / "out"')
    old = sys.argv; sys.argv = ["family.py", "--root", "root", "--parent", str(T / "start/step-200"), "--lcpp", "x", "--work", str(T), "--gens", str(gens)]; g = {"FAKE": fake, "__name__": "loop"}
    for i in range(2):                    # the second time must reuse everything and retrain nothing
        k = len(runs)
        with contextlib.redirect_stdout(io.StringIO()): exec(compile(src and code, "family.py", "exec"), g)
        if i: assert len(runs) == k, "resuming retrained something"
    sys.argv = old; L = [json.loads(x) for x in open(T / "fam/log.jsonl", encoding="utf-8")]; return true, runs, [x for x in L if x["kind"] == "SEALED EXAM"][0], [x for x in L if x["kind"] == "generation"][:gens]
true, runs, ex, gen = play(.03, 1)
kids = [r for r in runs if r[0] != "straight"]; fam = sum(r[4] for r in runs if r[0][0] == "g"); alone = sum(r[4] for r in runs if r[0][:4] == "solo" or r[0][:2] == "g1")
assert len({r[2] for r in runs}) == len(runs), "two children share a random start"; assert all(r[1] == "parent0" for r in runs if r[0][:4] == "solo")
assert ex["of"] == 300 and set(ex["right"]) == {"first parent", "family", "straight", "best of 9"}
print("children", len(kids), "| training steps: family", fam, "+ finding mistakes, best of 9", alone, ", straight", [r[4] for r in runs if r[0] == "straight"][0], "| resuming retrains nothing")
for gain in (0, .03):
    R = [play(gain, s) for s in range(12)]; swaps = sum(x["kept"] == "child" for r in R for x in r[3]); better = sum(r[2]["family_vs"]["first parent"]["luck"] < .05 and r[2]["family_vs"]["first parent"]["gained"] > r[2]["family_vs"]["first parent"]["lost"] for r in R)
    print(f"children truly {gain:+.0%} each: child replaced parent {swaps}/36 times, 'family improved' declared {better}/12 times")
