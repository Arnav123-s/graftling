"""The teacher: give it a file of examples, get your own small AI and an honest score. Everything stays on this computer.
  python teach.py grow examples.csv --name my-helper --job "Sort my messages"      two columns: the message, and the right answer
  python teach.py ask my-helper "a new message"
  python teach.py check my-helper        a longer, fairer exam: every example gets a turn at being hidden
Some of your examples are hidden first, as an exam. Training never reads them. The small AI is also compared with a simple method that needs no AI."""
import argparse, collections, csv, json, math, os, random, re, shutil, socket, subprocess, sys, time, urllib.request
from pathlib import Path
HERE = Path(__file__).resolve().parent; HOME = Path(os.environ.get("GRAFTLING_HOME", Path.home() / ".graftling")); EXE = ".exe" if os.name == "nt" else ""
HEADS = set("message messages text input question sentence request example examples email title description answer answers label labels category type output reply result class topic".split())
words = lambda s: re.findall(r"[^\W_]+", s.casefold()); same = lambda s: " ".join(s.split()).casefold()

def read(path):
    """Two columns from a .csv, .tsv, .json or .jsonl file -> [(message, answer)]"""
    path = Path(path); raw = path.read_bytes()
    try: raw = raw.decode("utf-8-sig")
    except UnicodeDecodeError: raw = raw.decode("cp1252", errors="replace")                     # how Excel often saves a .csv
    if path.suffix.lower() in (".json", ".jsonl"):
        rows = json.loads(raw) if path.suffix.lower() == ".json" else [json.loads(l) for l in raw.splitlines() if l.strip()]
        rows = [list(r.values()) if isinstance(r, dict) else r for r in rows]
    else:
        rows = list(csv.reader(raw.splitlines(keepends=True), delimiter="\t" if path.suffix.lower() == ".tsv" else ";" if raw.split("\n")[0].count(";") > raw.split("\n")[0].count(",") else ","))
        if rows and len(rows[0]) >= 2 and all(c.strip().casefold() in HEADS for c in rows[0][:2]): rows = rows[1:]
    wrong = [i for i, r in enumerate(rows, 1) if r and len(r) != 2]
    if wrong: sys.exit(f"Each line needs exactly two parts, the message and the right answer. Line {wrong[0]} has {len(rows[wrong[0] - 1])}. If a message contains a comma, put it in \"quotes\".")
    return [(str(r[0]).strip(), str(r[1]).strip()) for r in rows if r]

def prepare(pairs, seed=0):
    """Clean the examples, work out the kind of job, and hide an exam. -> dict"""
    answers, first = collections.defaultdict(set), {}
    blank = sum(not m or not a for m, a in pairs); pairs = [(m, a) for m, a in pairs if m and a]
    spelling = {}; pairs = [(m, spelling.setdefault(same(a), a)) for m, a in pairs]                # "Bills" and "bills" are one answer
    for m, a in pairs: answers[same(m)].add(a); first.setdefault(same(m), (m, a))
    clash = [first[k][0] for k, v in answers.items() if len(v) > 1]; good = [p for k, p in first.items() if len(answers[k]) == 1]
    if len(good) < 40: sys.exit(f"Only {len(good)} usable examples. Please give at least 40; a few hundred is much better.")
    count = collections.Counter(a for _, a in good); sort = len(count) <= 20 and len(count) <= len(good) / 5
    if len(count) < 2: sys.exit("Every example has the same answer, so there is nothing to learn.")
    rare = [a for a, n in count.items() if n < 4] if sort else []
    good = [p for p in good if p[1] not in rare]; random.Random(seed).shuffle(good); n = min(100, len(good) // 4); exam, practice = good[:n], good[n:]
    if sort:                                                                                     # every answer in the exam must also be practised
        for a in set(count) - set(rare) - {a for _, a in practice}: i = next(i for i, p in enumerate(exam) if p[1] == a); practice.append(exam.pop(i))
    return dict(kind="sort" if sort else "write", labels=sorted(count.keys() - set(rare)) if sort else [], practice=practice, exam=exam, blank=blank, repeated=sum(len(answers[same(m)]) == 1 for m, _ in pairs) - sum(len(v) == 1 for v in answers.values()), clash=clash, rare=rare)

def simple(job):
    """The best we can do without AI. Sorting: count which words go with which answer. Writing: reuse the answer of the most similar message."""
    P = job["practice"]
    if job["kind"] == "sort":
        n, w = collections.Counter(a for _, a in P), collections.defaultdict(collections.Counter)
        for m, a in P: w[a].update(words(m))
        V = len({x for c in w.values() for x in c}); T = {a: sum(w[a].values()) for a in n}
        return lambda m: max(sorted(n), key=lambda a: math.log(n[a]) + sum(math.log((w[a][x] + 1) / (T[a] + V)) for x in words(m)))
    S = [(set(words(m)), a) for m, a in P]
    return lambda m: max(S, key=lambda s: len(s[0] & set(words(m))) / (len(s[0] | set(words(m))) or 1))[1]

def luck(a, b):
    """Chance of a gap at least this big if both were equally good. a, b: lists of right/wrong on the same messages."""
    g, l = sum(x > y for x, y in zip(a, b)), sum(x < y for x, y in zip(a, b)); n = g + l
    return min(1, 2 * sum(math.comb(n, i) for i in range(min(g, l) + 1)) / 2 ** n) if n else 1
def system(about, labels): return " ".join(x for x in [about.strip().rstrip(".") + ".", f"Answer with one of: {', '.join(labels)}." if labels else "Reply with the answer only."] if x)
def ask_with(h):
    def go(call, message):
        clean = message.replace("<|", "< |"); body = {"prompt": f"<|im_start|>system\n{h['system']}<|im_end|>\n<|im_start|>user\n{clean}<|im_end|>\n<|im_start|>assistant\n", "temperature": 0, "n_predict": 128, "stop": ["<|im_end|>"]}
        if h["labels"]: body["grammar"] = "root ::= " + " | ".join(json.dumps(x, ensure_ascii=False) for x in h["labels"])     # it can only pick one of your answers
        return call("/completion", body)["content"].strip()
    return go

class Brain:
    """The small AI, running on this computer only."""
    def __init__(self, model, threads):
        with socket.socket() as s: s.bind(("127.0.0.1", 0)); self.port = s.getsockname()[1]
        self.p = subprocess.Popen([str(HOME / f"llamacpp/bin/llama-server{EXE}"), "-m", str(model), "--host", "127.0.0.1", "--port", str(self.port), "-c", "2048", "-np", "1", "-t", str(threads)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "IDLE_PRIORITY_CLASS", 0))
    def call(self, path, body=None): return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"}), timeout=120))
    def __enter__(self):
        for _ in range(240):
            if self.p.poll() is not None: sys.exit("The small AI could not start.")
            try: self.call("/health"); return self.call
            except OSError: time.sleep(.25)
        self.p.terminate(); sys.exit("The small AI took too long to start.")
    def __exit__(self, *_): self.p.terminate(); self.p.wait(10)

def step(cmd, box, log):
    with open(box / log, "w", encoding="utf-8") as f: r = subprocess.run([str(c) for c in cmd], cwd=box, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUTF8": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1", "GRAFTLING_GENTLE": "1"})
    out = (box / log).read_text(encoding="utf-8", errors="replace")
    if r.returncode: sys.exit(f"Stopped at {log}:\n" + out[-1200:])
    return out

def span(right, of):
    """The likely range of the true score, out of 100 (95% Wilson range)."""
    p, z = right / of, 1.96; mid, half = (p + z * z / (2 * of)) / (1 + z * z / of), z * math.sqrt(p * (1 - p) / of + z * z / (4 * of * of)) / (1 + z * z / of)
    return max(0, round(100 * (mid - half))), min(100, round(100 * (mid + half)))
def judge(ai, base):
    p = luck(ai, base); return p, "better" if sum(ai) > sum(base) and p < .05 else "worse" if sum(ai) < sum(base) and p < .05 else "no clear difference"
def steps_for(n):
    """How long to practise: about three times through the examples, but never very short or very long."""
    return max(150, min(400, 3 * -(-n // 8)))
def raise_one(box, q, practice, about, a):
    """Train, merge and shrink one small AI into the file q. -> minutes, steps"""
    (box / "practice.json").write_text(json.dumps([{"system": about, "message": m, "reply": x} for m, x in practice]), encoding="utf-8")
    per = -(-len(practice) // 8); epochs = max(1, min(8, -(-a.steps // per))); total = min(a.steps, per * epochs); t0 = time.time()
    out = step([sys.executable, HERE / "train.py", "--model", HOME / "model", "--data", box / "practice.json", "--epochs", epochs, "--max-steps", total, "--out", box / "grown", "--threads", a.threads, "--lr", a.lr, "--max-seconds", 21600], box, "train.log")
    if '"why": "finished"' not in out: sys.exit("Growing stopped early because of the time, memory or battery limit. See " + str(box / "train.log"))
    mins = (time.time() - t0) / 60
    step([sys.executable, HERE / "merge.py", HOME / "model", box / f"grown/step-{total}", box / "merged"], box, "merge.log")
    step([sys.executable, HOME / "llamacpp/src/convert_hf_to_gguf.py", box / "merged", "--outfile", box / "big.gguf", "--outtype", "f16"], box, "convert.log"); step([HOME / f"llamacpp/bin/llama-quantize{EXE}", box / "big.gguf", q, "Q8_0"], box, "shrink.log")
    shutil.rmtree(box / "merged"); (box / "big.gguf").unlink()                                    # our own large in-between copies
    return mins, total

def turns(practice, n=3):
    """Split the practice examples into n groups that each take a turn as the exam, at most 100 at a time. -> [(practice, exam)]"""
    k = min(100, -(-len(practice) // n)); return [(practice[:i] + practice[i + k:], practice[i:i + k]) for i in range(0, n * k, k) if practice[i:i + k]]
def check(a):
    """The first exam plus three more. Each one tests a fresh small AI that never saw its exam. Your own AI is not changed."""
    box = HOME / "helpers" / a.name; f = box / "helper.json"
    if not f.is_file(): sys.exit(f"There is no finished helper called {a.name}.")
    h = json.loads(f.read_text(encoding="utf-8")); P = [(x["message"], x["reply"]) for x in json.loads((box / "practice.json").read_text(encoding="utf-8"))]; rows = json.loads((box / "exam-answers.json").read_text(encoding="utf-8")); T = turns(P)
    a.steps, a.lr = h.get("asked_steps", 150), h.get("lr", 1e-3); go = ask_with(h); print(f"Checking properly: {len(T)} more exams, about {max(1, round(h['grow_minutes'] * len(T)))} minutes or more. Your AI stays as it is.", flush=True)
    for i, (practice, exam) in enumerate(T, 1):
        part, done = box / f"check-{i}", box / f"check-{i}.json"
        if not done.is_file():                                                                   # a stopped check carries on where it was
            if part.exists(): shutil.rmtree(part)
            part.mkdir(); raise_one(part, part / "helper.gguf", practice, h["system"], a); easy = simple(dict(kind=h["kind"], practice=practice))
            with Brain(part / "helper.gguf", a.threads) as call: got = [dict(message=m, want=x, said=go(call, m), simple=easy(m)) for m, x in exam]
            done.write_text(json.dumps(got, indent=1), encoding="utf-8"); shutil.rmtree(part)
        got = json.loads(done.read_text(encoding="utf-8")); rows += got; print(f"  exam {i} of {len(T)}: small AI {sum(same(r['said']) == same(r['want']) for r in got)}, simple method {sum(same(r['simple']) == same(r['want']) for r in got)}, of {len(got)}", flush=True)
    ai, no = ([same(r[k]) == same(r["want"]) for r in rows] for k in ("said", "simple")); p, verdict = judge(ai, no); (lo, hi), n = span(sum(ai), len(ai)), len(ai)
    h["checked"] = dict(exam=n, ai_right=sum(ai), simple_right=sum(no), luck=round(p, 5), verdict=verdict); f.write_text(json.dumps(h, indent=1), encoding="utf-8")
    r = box / "recipe.toml"; r.write_text(r.read_text(encoding="utf-8").split("\n[checked]")[0] + "\n[checked]\n" + "\n".join(f"{k} = {json.dumps(v)}" for k, v in h["checked"].items()) + "\n", encoding="utf-8")
    print(f"\nALL {n} EXAM MESSAGES\n  Small AIs grown from your examples: {sum(ai)} right (likely {lo} to {hi} of every 100)\n  A simple method without AI: {sum(no)} right")
    print({"better": "The small AI is clearly better than the simple method.", "worse": "The small AI is worse than the simple method, so don't use it.", "no clear difference": "Still too close to call. If the score is good enough for you, use it; otherwise add more examples."}[verdict])

def grow(a):
    if not re.fullmatch(r"[\w-]{1,40}", a.name): sys.exit("Please use only letters, numbers and - in the name.")
    box = HOME / "helpers" / a.name
    if box.exists(): sys.exit(f"You already have a helper called {a.name}. Pick another name, or delete {box}.")
    job = prepare(read(a.file)); P, E = job["practice"], job["exam"]; about = system(a.job, job["labels"])
    print(f"Your job: {'sorting into ' + str(len(job['labels'])) + ' answers: ' + ', '.join(job['labels']) if job['labels'] else 'writing an answer'}\nPractising on {len(P)} examples. {len(E)} are hidden for the exam.")
    for n, t in ((job["blank"], "had an empty part"), (job["repeated"], "repeated an earlier message"), (len(job["clash"]), "had two different answers for the same message"), (len(job["rare"]), "answer(s) had fewer than 4 examples: " + ", ".join(job["rare"]))):
        if n: print(f"  Left out: {n} {t}")
    for m in job["clash"][:3]: print("    please decide on one answer for:", m)
    a.steps = a.steps or steps_for(len(P)); box.mkdir(parents=True); print("Growing. This can take a while, and you can keep using your computer...", flush=True)
    q = box / "helper.gguf"; mins, total = raise_one(box, q, P, about, a)
    h = dict(name=a.name, kind=job["kind"], labels=job["labels"], system=about); go, easy = ask_with(h), simple(job); common = collections.Counter(x for _, x in P).most_common(1)[0][0]
    with Brain(q, a.threads) as call: said = [go(call, m) for m, _ in E]
    right = lambda S: [same(s) == same(x) for s, (_, x) in zip(S, E)]; ai, no, guess = right(said), right([easy(m) for m, _ in E]), right([common] * len(E)); base = max(no, guess, key=sum); (p, verdict), (lo, hi) = judge(ai, base), span(sum(ai), len(E))
    h |= dict(exam=len(E), ai_right=sum(ai), simple_right=sum(no), always_the_commonest_answer=sum(guess), luck=round(p, 5), verdict=verdict, practice=len(P), steps=total, grow_minutes=round(mins, 1), asked_steps=a.steps, lr=a.lr); (box / "helper.json").write_text(json.dumps(h, indent=1), encoding="utf-8")
    (box / "exam-answers.json").write_text(json.dumps([dict(message=m, want=x, said=s, simple=easy(m)) for (m, x), s in zip(E, said)], indent=1), encoding="utf-8")
    (box / "recipe.toml").write_text("# Settings and scores only. No messages, answers or job description.\n" + "\n".join(f"{k} = {json.dumps(h[k])}" for k in ("kind", "practice", "steps", "grow_minutes", "exam", "ai_right", "simple_right", "always_the_commonest_answer", "luck", "verdict")) + f"\nanswers_to_choose_from = {len(job['labels'])}\nlr = {a.lr}\nthreads = {a.threads}\n", encoding="utf-8")
    print(f"\nEXAM: {len(E)} hidden messages\n  Your small AI:              {sum(ai)} right (likely {lo} to {hi} of every 100)\n  A simple method without AI: {sum(no)} right\n  Always the commonest answer: {sum(guess)} right")
    print({"better": "The small AI is clearly better than the simple method.", "worse": "The small AI is worse than the simple method, so don't use it. More or clearer examples may help.", "no clear difference": f"The small AI got {sum(ai) - sum(base)} more right, but with only {len(E)} exam messages that could be luck. For a longer, fairer exam: python teach.py check {a.name}" if sum(ai) > sum(base) else "The small AI is not better than the simple method, so it isn't worth using for this job yet."}[verdict])
    for (m, x), s, ok in [z for z in zip(E, said, ai) if not z[2]][:5]: print(f"  got wrong: {m!r} -> {s!r}, should be {x!r}")
    print(f"Growing took {mins:.1f} minutes. Try it: python teach.py ask {a.name} \"your message\"")

def second_look(practice): return simple(dict(kind="sort", practice=[(x["message"], x["reply"]) for x in json.loads(Path(practice).read_text(encoding="utf-8"))]))

def ask(a):
    f = HOME / "helpers" / a.name / "helper.json"
    if not f.is_file(): sys.exit(f"There is no finished helper called {a.name}.")
    h = json.loads(f.read_text(encoding="utf-8"))
    with Brain(f.with_name("helper.gguf"), 2) as call: said = ask_with(h)(call, a.message)
    print(said)
    if h["kind"] == "sort" and same(second_look(f.with_name("practice.json"))(a.message)) != same(said): print("(please check: the simple method gives a different answer)")
    if h["kind"] == "write": print("(please check: small AIs often miss or mix up a detail when they write)")
    print(f"(it got {h['ai_right']} of {h['exam']} exam messages right)")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); s = p.add_subparsers(dest="do", required=True); g = s.add_parser("grow"); g.add_argument("file"); g.add_argument("--name", required=True); g.add_argument("--job", required=True)
    g.add_argument("--steps", type=int); g.add_argument("--threads", type=int, default=2); g.add_argument("--lr", type=float, default=1e-3); c = s.add_parser("check"); c.add_argument("name"); c.add_argument("--threads", type=int, default=2); q = s.add_parser("ask"); q.add_argument("name"); q.add_argument("message"); a = p.parse_args(); {"grow": grow, "ask": ask, "check": check}[a.do](a)
