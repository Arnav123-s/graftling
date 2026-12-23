"""The page must explain bad files in plain words, stay on this computer, and never touch an AI you already have."""
import http.client, json, os, tempfile, threading
from pathlib import Path
os.environ["GRAFTLING_HOME"] = tempfile.mkdtemp()
import make
web, work = make.serve(); threading.Thread(target=web.serve_forever, daemon=True).start(); host = f"127.0.0.1:{web.server_port}"
def go(path, body=None, **h):
    c = http.client.HTTPConnection(host); c.request("POST" if body is not None else "GET", path, json.dumps(body) if body is not None else None, {"Host": host, "Content-Type": "application/json", **h}); r = c.getresponse(); t = r.read(); return r.status, json.loads(t) if path != "/" else t.decode()
good = "message,answer\n" + "".join(f'"bill {i}, please",money\nparty {i},fun\n' for i in range(40))
assert "Grow your own" in go("/")[1] and go("/list") == (200, []) and go("/status") == (200, {"state": "idle"})
code, j = go("/look", dict(file="a.csv", text=good)); assert code == 200 and j["labels"] == ["fun", "money"] and (j["practice"], j["exam"]) == (60, 20), j
for bad, why in ((dict(file="a.xlsx", text="x"), "Save as"), (dict(file="a.csv", text="hi,there\n"), "at least 40"), (dict(file="a.csv", text="a,b,c\n"), "two parts")): code, j = go("/look", bad); assert code == 422 and why in j["why"], j
c = http.client.HTTPConnection(host); c.request("GET", "/list", headers={"Host": "evil.example"}); assert c.getresponse().status == 404          # other websites can't read it
assert go("/look", dict(file="a.csv", text=good), **{"Content-Type": "text/plain"})[0] == 400 and go("/ask", dict(name="../x", message="hi"))[0] == 422 and go("/check", dict(name="nobody"))[0] == 422
(make.BOX / "bills").mkdir(parents=True); code, j = go("/grow", dict(file="a.csv", text=good, job="sort", name="Bills!")); assert code == 200 and j["name"] == "bills-2", j      # a taken name gets a new one
work.p.wait(60); s = go("/status")[1]; assert s["state"] == "failed" and "The details are in" in s["why"] and len(s["why"]) < 500 and not list((make.BOX / "bills").iterdir()), s                               # no model here, so it must fail out loud
work.stop(); web.shutdown(); print("page checks pass")
