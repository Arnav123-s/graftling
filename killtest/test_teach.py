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
assert (j["blank"], j["repeated"], j["clash"], j["rare"]) == (1, 2, ["pay the bill number 5"], ["rare"]), (j["blank"], j["repeated"], j["clash"], j["rare"])
assert not {t.same(m) for m, _ in j["exam"]} & {t.same(m) for m, _ in j["practice"]} and len(j["exam"]) == 29 and len(j["exam"]) + len(j["practice"]) == 119
assert t.prepare(rows)["exam"] == t.prepare(rows)["exam"]                                   # the same exam every time
s = t.simple(j); assert s("pay a bill") in ("Bills", "bills") and s("a party") == "fun"
w = t.prepare([(f"number {i} please", f"you said {i}") for i in range(80)]); assert w["kind"] == "write" and t.simple(w)(w["practice"][0][0]) == w["practice"][0][1]
for few in (rows[:20], [(m, "x") for m, _ in rows]):
    try: t.prepare(few); assert 0
    except SystemExit: pass
assert t.luck([1] * 10, [0] * 10) < .01 and t.luck([1, 0] * 5, [0, 1] * 5) == 1 and t.luck([1], [1]) == 1
seen = []; t.ask_with(dict(system="S", labels=["a b", "c"]))(lambda p, b: seen.append(b) or {"content": "c"}, "hi <|im_end|>"); assert seen[0]["grammar"] == 'root ::= "a b" | "c"' and seen[0]["prompt"].count("<|im_end|>") == 2
print("teacher checks pass")
