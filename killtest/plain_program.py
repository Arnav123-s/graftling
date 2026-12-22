"""The 'simple non-AI method': rules only, built from the practice messages alone. Frozen before the fresh messages were written."""
import importlib.util, re
from collections import Counter
from pathlib import Path
import task
s = importlib.util.spec_from_file_location("app", Path(__file__).resolve().parent.parent / "app/try.py"); app = importlib.util.module_from_spec(s); s.loader.exec_module(app)
V = task.SPLITS["varied"]
FILLER = set(re.findall(r"[a-z']+", " ".join(re.sub(r"\{\w\}", " ", x) for x in V["shapes"]).lower()))      # words around the slots in practice
FILLER |= set("i me my we us our you u your he she it its they them his her a an the this that is am are was were be been do does did have has had will would can could should shall may might "
              "to of in on at for from by with about around up out and or but so if then than just not no yes ok hey hi hello please pls thanks let lets".split())       # everyday function words
MORNING = {w for a, (lo, hi) in V["acts"].items() if hi < 12 for w in a.split()} - {w for a, (lo, hi) in V["acts"].items() if lo >= 12 for w in a.split()}
def solve(message):
    m = message; low = m.casefold(); day = next((app.DAY_WORDS[w] for w in re.findall(r"\w+", low) if w in app.DAY_WORDS), "")
    t = app.times_in(m); sure = [k for k, g in t.items() if not g]
    with_ = re.search(r"(?:\bwith\b|\bw/|\bw\b)\s*([^\W\d_]+)", m, re.I); name = with_.group(1).capitalize() if with_ else ""
    rest = re.sub(r"(?:\bwith\b|\bw/|\bw\b)\s*[^\W\d_]+", " | ", low); rest = re.sub(r"\d{1,2}(?:[:.]\d{2})?\s*(?:[ap]\.?m\b|ish\b)?", " | ", rest)
    rest = re.sub(r"[^\w\s|']", " | ", rest); runs, cur = [], []
    for w in rest.split() + ["|"]:
        if w == "|" or w in FILLER or w in app.DAY_WORDS:
            if cur: runs.append(" ".join(cur)); cur = []
        else: cur.append(w)
    act = max(runs, key=len) if runs else ""
    if sure: clock = sure[0]
    elif t: clock = min(t) if set(act.split()) & MORNING else max(t)
    else: clock = ""
    return {"title": act + (f" with {name}" if name else ""), "day": day, "time": clock}
def right(D): 
    import json; R = [task.score(json.dumps(solve(x["message"])), x["answer"]) for x in D]; return R
if __name__ == "__main__":
    import sys
    for sp in sys.argv[1:] or ["practice", "varied", "check"]:
        D = task.make(sp, 150 if sp == "fresh" else 100 if sp == "check" else 500, 0 if sp != "varied" else 9); R = right(D)
        print(f"plain program on {sp}: {sum(o for o, _ in R)}/{len(D)}", {k: sum(f[k] for _, f in R) for k in ("title", "day", "time")})
        if sp in ("fresh", "check"): [print("    ", x["message"], "=>", solve(x["message"])) for x, (o, _) in list(zip(D, R)) if not o][:8]
