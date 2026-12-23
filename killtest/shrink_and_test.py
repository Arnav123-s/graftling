"""Convert -> compress -> run in llama.cpp -> score. Same exact prompt text for every model."""
import argparse, json, os, socket, subprocess, sys, time, urllib.request, psutil
from pathlib import Path
from transformers import AutoTokenizer
import task
p = argparse.ArgumentParser(); p.add_argument("--model", required=True); p.add_argument("--lcpp", required=True); p.add_argument("--work", required=True)
p.add_argument("--label", required=True); p.add_argument("--data", default="check"); p.add_argument("--seed", type=int, default=0); p.add_argument("--reuse", action="store_true"); p.add_argument("--short", action="store_true"); p.add_argument("--fmt", choices=["json", "compact"], default="json"); p.add_argument("--quant", default="Q8_0"); p.add_argument("--n", type=int, default=100); p.add_argument("--threads", type=int, default=6)
a = p.parse_args(); W, B = Path(a.work), Path(a.lcpp); W.mkdir(parents=True, exist_ok=True)
low = getattr(subprocess, "IDLE_PRIORITY_CLASS" if os.environ.get("GRAFTLING_GENTLE") else "BELOW_NORMAL_PRIORITY_CLASS", 0); exe = ".exe" if os.name == "nt" else ""; t0 = time.time()
def run(cmd, log):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, errors="replace", creationflags=low, cwd=W)
    (W / log).write_text(r.stdout + r.stderr, encoding="utf-8")
    if r.returncode: sys.exit(f"FAILED {log}:\n" + (r.stdout + r.stderr)[-1500:])
f16, q = W / f"{a.label}-f16.gguf", W / f"{a.label}-{a.quant}.gguf"
if not (a.reuse and q.is_file()): run([sys.executable, B / "src/convert_hf_to_gguf.py", a.model, "--outfile", f16, "--outtype", "f16"], f"{a.label}-convert.log")
if not (a.reuse and q.is_file()): run([B / f"bin/llama-quantize{exe}", f16, q, a.quant], f"{a.label}-quantize.log")
shrink_s = time.time() - t0
with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
log = open(W / f"{a.label}-server.log", "w")
srv = subprocess.Popen([str(B / f"bin/llama-server{exe}"), "-m", str(q), "--host", "127.0.0.1", "--port", str(port), "-c", "1024", "-np", "1", "-t", str(a.threads)], stdout=log, stderr=log, creationflags=low)
def call(path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=60))
try:
    for _ in range(120):
        if srv.poll() is not None: sys.exit("server stopped early, see log")
        try:
            if call("/health").get("status") == "ok": break
        except OSError: time.sleep(.25)
    else: sys.exit("server never became ready")
    tok = AutoTokenizer.from_pretrained(a.model); rows, fields, tps = [], {}, []
    for ex in task.make(a.data, a.n, a.seed):
        t = time.time(); o = call("/completion", {"prompt": tok.apply_chat_template(task.messages(ex, a.short), tokenize=False, add_generation_prompt=True), "temperature": 0, "n_predict": 64, "stop": ["<|im_end|>"], "cache_prompt": True})
        ok, f = task.score(task.to_json(o["content"], a.fmt), ex["answer"]); tps.append(o["timings"]["predicted_per_second"])
        for k, v in f.items(): fields[k] = fields.get(k, 0) + v
        rows.append({**ex, "output": o["content"], "ok": ok, "fields": f, "seconds": round(time.time() - t, 3)})
    mem = psutil.Process(srv.pid).memory_info(); mem = getattr(mem, "peak_wset", mem.rss) / 1e9
finally: srv.terminate(); srv.wait(10); log.close()
Path(f"outputs-{'' if a.data == 'check' else a.data + '-'}{a.label}-{a.quant}.jsonl").write_text("\n".join(json.dumps(x) for x in rows), encoding="utf-8")
sec = sorted(x["seconds"] for x in rows)
rec = dict(kind="test", data=a.data, short=a.short, fmt=a.fmt, when=time.strftime("%F %T"), label=a.label, quant=a.quant, right=sum(x["ok"] for x in rows), of=len(rows), fields_right=fields, tokens_per_s=round(sorted(tps)[len(tps) // 2], 1),
    median_answer_s=sec[len(sec) // 2], file_mb=round(q.stat().st_size / 1e6, 1), run_peak_gb=round(mem, 2), shrink_seconds=round(shrink_s, 1), total_seconds=round(time.time() - t0, 1))
print(json.dumps(rec)); open("runs.jsonl", "a").write(json.dumps(rec) + "\n")
for x in rows[:4]: print("  ", x["message"], "=>", x["output"][:110].replace("\n", " "), "| right" if x["ok"] else "| wrong")
