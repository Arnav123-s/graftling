"""Grow your own small AI from a file, in your browser. Everything stays on this computer."""
import argparse, http.server, json, os, re, signal, subprocess, sys, tempfile, threading, webbrowser
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE.parent / "killtest"))
import teach
BOX = teach.HOME / "helpers"

class Work:
    """One AI grows at a time. One finished AI is kept awake for trying out."""
    def __init__(self): self.lock = threading.Lock(); self.p = self.name = self.log = self.brain = self.awake = None
    def growing(self): return self.p is not None and self.p.poll() is None
    def check(self, d):
        """Look at the file without growing anything."""
        end = Path(d["file"]).suffix.lower()
        if end not in (".csv", ".tsv", ".json", ".jsonl"): sys.exit("Please use a .csv file. In Excel or Google Sheets, choose Save as or Download, then CSV.")
        with tempfile.TemporaryDirectory() as t: f = Path(t) / ("examples" + end); f.write_text(d["text"], encoding="utf-8", newline=""); return teach.prepare(teach.read(f)), end
    def look(self, d):
        j, _ = self.check(d); return dict(kind=j["kind"], labels=j["labels"], practice=len(j["practice"]), exam=len(j["exam"]), blank=j["blank"], repeated=j["repeated"], clash=j["clash"][:5], clashes=len(j["clash"]), rare=j["rare"], minutes=max(3, round(teach.steps_for(len(j["practice"])) * 1.9 / 60)), sample=j["practice"][:3])
    def grow(self, d):
        with self.lock:
            if self.growing(): sys.exit("Another AI is still growing. Please wait for it to finish.")
            _, end = self.check(d); about = d["job"].strip()[:300] or "Answer the message"
            base = re.sub(r"[^a-z0-9]+", "-", d["name"].lower()).strip("-")[:30] or "helper"; name, i = base, 2
            while (BOX / name).exists(): name, i = f"{base}-{i}", i + 1                        # never touch an AI you already have
            t = tempfile.TemporaryDirectory(); f = Path(t.name) / ("examples" + end); f.write_text(d["text"], encoding="utf-8", newline=""); return self.start(t, name, "grow", str(f), "--name", name, "--job", about)
    def longer(self, d):
        """Every example gets a turn at being hidden. The AI itself is not changed."""
        with self.lock:
            if self.growing(): sys.exit("Another AI is still growing. Please wait for it to finish.")
            name = d["name"]
            if not re.fullmatch(r"[\w-]{1,40}", name) or not (BOX / name / "helper.json").is_file(): sys.exit("That AI isn't here any more.")
            return self.start(tempfile.TemporaryDirectory(), name, "check", name)
    def start(self, folder, name, *what):
            self.sleep(); self.dir, self.name, self.what, self.log = folder, name, what[0], Path(folder.name) / "said.txt"
            self.p = subprocess.Popen([sys.executable, str(HERE.parent / "killtest/teach.py"), *what], stdout=open(self.log, "w"), stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUTF8": "1"}, start_new_session=os.name != "nt")
            return dict(name=name)
    def status(self):
        if not self.p: return dict(state="idle")
        code = self.p.poll(); box = BOX / self.name
        if code is None and self.what == "check":
            now = 1 + len(list(box.glob("check-*.json"))); at = box / f"check-{now}/train.log"; steps = re.findall(r"^step (\d+)/(\d+)", at.read_text(encoding="utf-8", errors="replace"), re.M) if at.is_file() else []
            return dict(state="growing", name=self.name, stage="check", exam=min(now, 3), step=int(steps[-1][0]) if steps else 0, of=int(steps[-1][1]) if steps else 150)
        if code is None:
            try: steps = re.findall(r"^step (\d+)/(\d+)", (box / "train.log").read_text(encoding="utf-8", errors="replace"), re.M)
            except OSError: steps = []
            stage = "exam" if (box / "helper.gguf").exists() else "finishing" if (box / "merge.log").exists() else "practising"
            return dict(state="growing", name=self.name, stage=stage, step=int(steps[-1][0]) if steps else 0, of=int(steps[-1][1]) if steps else 150)
        if code or not (box / "helper.json").exists(): return dict(state="failed", why=(self.log.read_text(encoding="utf-8", errors="replace").strip().splitlines() or ["No reason was given."])[-1][:300] + f" The details are in {box}.")
        return dict(state="done", **self.card(self.name))
    def card(self, name):
        h = json.loads((BOX / name / "helper.json").read_text(encoding="utf-8")); wrong = [x for x in json.loads((BOX / name / "exam-answers.json").read_text(encoding="utf-8")) if teach.same(x["said"]) != teach.same(x["want"])]
        return {k: h[k] for k in ("name", "kind", "labels", "exam", "ai_right", "simple_right", "verdict", "grow_minutes")} | dict(wrong=wrong[:5], checked=h.get("checked"), range=teach.span(*[(h.get("checked") or h)[k] for k in ("ai_right", "exam")]))
    def list(self): return [self.card(f.parent.name) for f in sorted(BOX.glob("*/helper.json"), key=lambda f: -f.stat().st_mtime)]
    def ask(self, d):
        with self.lock:
            name = d["name"]; f = BOX / name / "helper.json"
            if not re.fullmatch(r"[\w-]{1,40}", name) or not f.is_file(): sys.exit("That AI isn't here any more.")
            h = json.loads(f.read_text(encoding="utf-8"))
            if self.awake != name:
                self.sleep(); b = teach.Brain(f.with_name("helper.gguf"), 2); self.call = b.__enter__(); self.brain, self.awake = b, name
                self.second = teach.second_look(f.with_name("practice.json")) if h["kind"] == "sort" else None
            m = d["message"].strip()[:1000]; said = teach.ask_with(h)(self.call, m)
            return dict(answer=said, check=teach.same(self.second(m)) != teach.same(said) if self.second else True)
    def sleep(self):
        if self.brain: self.brain.__exit__()
        self.brain = self.awake = None
    def stop(self):
        self.sleep()
        if self.growing():
            if os.name == "nt": subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.p.pid)], capture_output=True)
            else: os.killpg(self.p.pid, signal.SIGTERM)

def serve(port=0):
    work = Work(); GET = {"/status": work.status, "/list": work.list}; POST = {"/look": work.look, "/grow": work.grow, "/check": work.longer, "/ask": work.ask}
    class Page(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass                     # never write messages to a log
        def send(self, code, body, kind="application/json"):
            self.send_response(code); self.send_header("Content-Type", kind + "; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
        def run(self, f, *x):
            try: self.send(200, json.dumps(f(*x)).encode())
            except SystemExit as e: self.send(422, json.dumps(dict(why=str(e.code))).encode())          # teach.py explains problems in plain words
            except Exception as e: self.send(500, json.dumps(dict(why=f"Something went wrong ({type(e).__name__}).")).encode())
        def ours(self): return self.headers.get("Host") in (f"127.0.0.1:{web.server_port}", f"localhost:{web.server_port}")
        def do_GET(self):
            if not self.ours(): self.send(404, b"{}")
            elif self.path == "/": self.send(200, (HERE / "make.html").read_bytes(), "text/html")
            elif self.path in GET: self.run(GET[self.path])
            else: self.send(404, b"{}")
        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.ours() or self.path not in POST or self.headers.get("Content-Type") != "application/json" or n > 20_000_000: return self.send(400, b'{"why": "That file is too big."}')
            self.run(POST[self.path], json.loads(self.rfile.read(n)))
    web = http.server.ThreadingHTTPServer(("127.0.0.1", port), Page); return web, work

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--port", type=int, default=0); p.add_argument("--no-browser", action="store_true"); a = p.parse_args()
    if not (teach.HOME / "model/model.safetensors").is_file(): sys.exit("Please run setup first: bash killtest/setup.sh")
    web, work = serve(a.port); url = f"http://127.0.0.1:{web.server_port}/"; print(f"Graftling is ready: {url}\nKeep this window open while your AI grows. Close it to stop.", flush=True)
    if hasattr(signal, "SIGTERM"): signal.signal(signal.SIGTERM, lambda *_: sys.exit())
    if not a.no_browser: threading.Timer(.3, webbrowser.open, [url]).start()
    try: web.serve_forever()
    except KeyboardInterrupt: pass
    finally: work.stop()
