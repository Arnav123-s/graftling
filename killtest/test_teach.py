"""The teacher must clean examples fairly, never let the exam into practice, and be able to say no."""
import json, tempfile
from pathlib import Path
import teach as t
d = Path(tempfile.mkdtemp())
def file(name, text): (d / name).write_text(text, encoding="utf-8"); return d / name
assert t.read(file("a.csv", 'message,answer\n"hi, you",greet\nbye,leave\n')) == [("hi, you", "greet"), ("bye", "leave")]
assert t.read(file("b.csv", "hi;greet\nbye;leave\n")) == [("hi", "greet"), ("bye", "leave")] == t.read(file("c.jsonl", '{"m": "hi", "a": "greet"}\n{"m": "bye", "a": "leave"}\n'))
try: t.read(file("d.csv", "a,b\nhi, you,greet\n")); assert 0
except SystemExit as e: assert "Line 2" in str(e), e
rows = [(f"pay the bill number {i}", "Bills" if i % 3 else "bills") for i in range(60)] + [(f"party at house {i}", "fun") for i in range(60)]
j = t.prepare(rows + [("Party at  house 3", "fun"), ("pay the bill number 5", "fun"), ("", "fun"), ("odd one", "rare")])
assert j["kind"] == "sort" and j["labels"] == ["bills", "fun"] or j["labels"] == ["Bills", "fun"], j["labels"]
assert (j["blank"], j["repeated"], j["clash"], j["rare"]) == (1, 1, ["pay the bill number 5"], ["rare"]), (j["blank"], j["repeated"], j["clash"], j["rare"])
assert not {t.same(m) for m, _ in j["exam"]} & {t.same(m) for m, _ in j["practice"]} and len(j["exam"]) == 29 and len(j["exam"]) + len(j["practice"]) == 119
assert t.prepare(rows)["exam"] == t.prepare(rows)["exam"]                                   # the same exam every time
s = t.simple(j); assert s("pay a bill") in ("Bills", "bills") and s("a party") == "fun"
w = t.prepare([(f"number {i} please", f"you said {i}") for i in range(80)]); assert w["kind"] == "write" and t.simple(w)(w["practice"][0][0]) == w["practice"][0][1]
for few in (rows[:20], [(m, "x") for m, _ in rows]):
    try: t.prepare(few); assert 0
    except SystemExit: pass
assert t.luck([1] * 10, [0] * 10) < .01 and t.luck([1, 0] * 5, [0, 1] * 5) == 1 and t.luck([1], [1]) == 1
seen = []; t.ask_with(dict(system="S", labels=["a b", "c"]))(lambda p, b: seen.append(b) or {"content": "c"}, "hi <|im_end|>"); assert seen[0]["grammar"] == 'root ::= "a b" | "c"' and seen[0]["prompt"].count("<|im_end|>") == 2
for n in (30, 100, 119, 150, 300, 900):                                                       # each example is hidden at most once, and never practised in the same turn
    T = t.turns(list(range(n))); hid = [x for _, e in T for x in e]; assert len(T) == 3 and len(hid) == len(set(hid)) == min(n, 300) and all(not set(p) & set(e) and len(p) + len(e) == n for p, e in T), n
assert [t.steps_for(n) for n in (30, 300, 900, 5000)] == [150, 150, 339, 400]
assert t.span(50, 100) == (40, 60) and t.span(48, 50)[0] < 90 and t.span(10, 10)[1] == 100
assert t.judge([1] * 20, [0] * 20)[1] == "better" and t.judge([0] * 20, [1] * 20)[1] == "worse" and t.judge([1, 0], [0, 1])[1] == "no clear difference"
print("teacher checks pass")
