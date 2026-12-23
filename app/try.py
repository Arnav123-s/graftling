"""Use a grown child in your browser. Everything stays on this computer. Needs only Python and llama.cpp."""
import argparse, datetime as dt, http.server, json, os, re, socket, subprocess, sys, threading, time, urllib.request, webbrowser
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / "killtest")]
import task
from dates import read_dates
WEEK = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

DAY_WORDS = {w: d for d, ws in task.DAYS.items() for w in ws} | {"tonight": "today", "2day": "today", "tmw": "tomorrow", "2moro": "tomorrow", "thur": "thursday", "weds": "wednesday"}

HOURS = {w: i for i, w in enumerate("one two three four five six seven eight nine ten eleven twelve".split(), 1)}
MINUTES = {"oh five": 5, "five": 5, "ten": 10, "fifteen": 15, "twenty": 20, "twenty five": 25, "thirty": 30, "thirty five": 35, "forty": 40, "forty five": 45, "fifty": 50, "fifty five": 55}

def digits(message):
    """Spoken clock times to digits: "two thirty pm" -> "2:30 pm", "ten o'clock" -> "10", "at seven tomorrow" -> "at 7 tomorrow"."""
    h, m = "|".join(HOURS), "|".join(sorted(MINUTES, key=len, reverse=True)); after = "|".join(DAY_WORDS) + "|on|in the|for|with|this|next|and"
    def put(x): mm = MINUTES.get((x["m"] or "").lower(), 0); return str(HOURS[x["h"].lower()]) + (f":{mm:02d}" if mm else "")
    for rule in (rf"\b(?P<h>{h})(?: hundred)?(?: and)?(?: (?P<m>{m}))?(?= ?[ap]\.? ?m\b)", rf"\b(?P<h>{h})(?: (?P<m>{m}))? o['\u2019 ]? ?clock\b", rf"(?<=\bat )(?P<h>{h})(?: (?P<m>{m}))?(?=\s*(?:$|[,.!?]|(?:{after})\b))"):
        message = re.sub(rule, put, message, flags=re.I)
    return message

def times_in(message):
    """Every clock time the message could mean -> {HH:MM: is am/pm a guess?}. Plain rules, no AI."""
    found, m = {}, message.casefold()
    for w, t in (("noon", "12:00"), ("midday", "12:00"), ("midnight", "00:00")):
        if re.search(rf"\b{w}\b", m): found[t] = False
    for h, mm, half in re.findall(r"(?<![\d:.])(\d{1,2})(?:[:.](\d{2}))?\s*([ap]\.?m\b)?(?![\d:])", m):
        h, mm = int(h), int(mm or 0)
        if h > 23 or mm > 59: continue
        if half and 1 <= h <= 12: found[f"{h % 12 + 12 * (half[0] == 'p'):02d}:{mm:02d}"] = False
        elif h > 12 or h == 0: found[f"{h:02d}:{mm:02d}"] = False
        else:
            zero = re.search(rf"(?<!\d)0{h}[:.]{mm:02d}", m)      # 07:30 is written the 24-hour way
            for x in ([h] if zero else [h % 12, h % 12 + 12]): found.setdefault(f"{x:02d}:{mm:02d}", not zero)
    return found

def prompt(message):
    clean = message.replace("<|", "< |")                    # a message must never act as an instruction to the model
    return f"<|im_start|>system\n{task.SYSTEM}<|im_end|>\n<|im_start|>user\n{clean}<|im_end|>\n<|im_start|>assistant\n"

def check(message, text, today):
    """Turn the model's words into an entry, and list every promise it broke."""
    m = re.search(r"\{.*?\}", text, re.S)
    try: got = json.loads(m.group(0)) if m else {}
    except ValueError: got = {}
    title, day, clock = (str(got.get(k) or "").strip() for k in ("title", "day", "time")); doubts = []
    words = lambda s: re.findall(r"[^\W\d_]+", s.casefold())
    if not title or any(w not in words(message) and w != "with" for w in words(title)): doubts.append("title")
    said = {DAY_WORDS[w] for w in re.findall(r"\w+", message.casefold()) if w in DAY_WORDS}; clocks = times_in(message); day = day.casefold(); date = None
    missing = [k for k, v in (("day", said), ("time", clocks)) if not v]     # never fill in what nobody said
    wrong_day, wrong_time = day not in said, clock not in clocks
    if wrong_day: day = min(said) if len(said) == 1 else ""                 # one clear day or time in the message wins, but stays marked
    if wrong_time: clock = min(clocks) if len(clocks) == 1 else ""
    if day in ("today", "tomorrow"): date = today + dt.timedelta(days=day == "tomorrow")
    elif day in WEEK: date = today + dt.timedelta(days=(WEEK.index(day) - today.weekday()) % 7)
    if wrong_day or len(said) > 1: doubts.append("day")
    if wrong_time: doubts.append("time")
    return {"title": title, "date": date.isoformat() if date else "", "time": clock, "doubts": doubts, "missing": missing, "guessed_half": clocks.get(clock, False)}

def title_rules(message):
    """A grammar for llama.cpp: copy the title from the message, in order. It may start at any word and stop after any word,
    skips days and times, reads "w/" as "with", and never crosses punctuation."""
    clock = re.compile(r"\d{1,2}([:.]\d{2})?(ish|[ap]\.?m\.?)?|[ap]\.?m\.?|ish|noon|midday|midnight"); words, cut = [], False
    for t in re.findall(r"w/|\d{1,2}[:.]\d{2}\w*|[^\W_]+(?:[-'\u2019][^\W_]+)*|[^\w\s]", message):
        low = t.casefold()
        if low in ("w/", "w"): words.append(("with", cut)); cut = False
        elif not re.match(r"\w", t): cut = True
        elif low not in DAY_WORDS and not clock.fullmatch(low): words.append((t, cut)); cut = False
    forms = lambda w: "(" + " | ".join(json.dumps(x, ensure_ascii=False) for x in dict.fromkeys([w, w.lower(), w[:1].upper() + w[1:]])) + ")"
    rules = [f'w{i} ::= {forms(w)} ("\\""' + (f' | " " w{i + 1}' if i + 1 < len(words) and not words[i + 1][1] else "") + ")" for i, (w, _) in enumerate(words)]
    starts = [f"w{i}" for i, (w, _) in enumerate(words) if w != "with"]
    return "root ::= " + " | ".join(starts) + "\n" + "\n".join(rules) if starts else ""

def answer(message, ask, today):
    """Ask once. If the title has a word the message never used, write only the title again, copying from the message. It stays marked "please check"."""
    message, found = read_dates(message, today, DAY_WORDS); message = digits(message); first = {"prompt": prompt(message), "temperature": 0, "n_predict": 64, "stop": ["<|im_end|>"]}; r = check(message, ask("/completion", first)["content"], today)
    if "title" in r["doubts"] and title_rules(message):
        again = ask("/completion", {**first, "prompt": first["prompt"] + '{"title": "', "n_predict": 48, "grammar": title_rules(message)})["content"].split('"')[0].strip()
        if again: r["title"] = again
    r["repeat"] = found["repeat"] if found else ""
    if found and found["date"]: r["date"] = found["date"]
    if found and found["unsure"] and "day" not in r["doubts"]: r["doubts"].append("day")
    if found and found["ends"]: r["doubts"].append("repeat")
    return r

def free_port():
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]

def main():
    p = argparse.ArgumentParser(); home = Path(os.environ.get("GRAFTLING_HOME", Path.home() / ".graftling"))
    p.add_argument("--model"); p.add_argument("--server", default=str(home / f"llamacpp/bin/llama-server{'.exe' if os.name == 'nt' else ''}")); p.add_argument("--port", type=int, default=0)
    p.add_argument("--threads", type=int, default=4); p.add_argument("--no-browser", action="store_true"); a = p.parse_args()
    grown = sorted((home / "work").glob("*-Q8_0.gguf"), key=lambda f: f.stat().st_mtime)
    model = a.model or (str(grown[-1]) if grown else sys.exit("No child found yet. Grow one first: bash killtest/grow.sh my-first-child"))
    for f in (model, a.server):
        if not Path(f).is_file(): sys.exit(f"Can't find {f}")
    brain, page = free_port(), a.port or free_port()
    srv = subprocess.Popen([a.server, "-m", model, "--host", "127.0.0.1", "--port", str(brain), "-c", "1024", "-np", "1", "-t", str(a.threads)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    def ask(path, body=None):
        r = urllib.request.Request(f"http://127.0.0.1:{brain}{path}", json.dumps(body).encode() if body else None, {"Content-Type": "application/json"})
        return json.load(urllib.request.urlopen(r, timeout=60))
    class Page(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass                     # never write messages to a log
        def send(self, code, body, kind="application/json"):
            self.send_response(code); self.send_header("Content-Type", kind + "; charset=utf-8"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def ours(self): return self.headers.get("Host") in (f"127.0.0.1:{page}", f"localhost:{page}")
        def do_GET(self):
            if self.ours() and self.path == "/": self.send(200, (HERE / "page.html").read_bytes(), "text/html")
            else: self.send(404, b"{}")
        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            if not self.ours() or self.path != "/ask" or self.headers.get("Content-Type") != "application/json" or n > 4000: return self.send(400, b"{}")
            try:
                msg = str(json.loads(self.rfile.read(n))["message"]).strip()[:500]; t = time.time()
                self.send(200, json.dumps({**answer(msg, ask, dt.date.today()), "seconds": round(time.time() - t, 1)}).encode())
            except Exception: self.send(500, b"{}")
    try:
        for _ in range(240):
            if srv.poll() is not None: sys.exit("The model could not start.")
            try: ask("/health"); break
            except OSError: time.sleep(.25)
        else: sys.exit("The model took too long to start.")
        web = http.server.ThreadingHTTPServer(("127.0.0.1", page), Page); url = f"http://127.0.0.1:{page}/"
        print(f"Graftling is ready: {url}\nClose this window to stop it.", flush=True)
        if not a.no_browser: threading.Timer(.3, webbrowser.open, [url]).start()
        web.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.terminate()
if __name__ == "__main__": main()
