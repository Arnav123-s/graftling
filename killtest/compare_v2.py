"""Is the many-words model better than version 1? Judged once on exam2 (300 sealed messages), on the laptop, through the app's own code.

PASS MARKS, written before any many-words model was trained (22 Dec 2026):
  1. More entries fully right than version 1, luck below 5%.
  2. Fewer wrong entries shown without "please check" than version 1.
Both must pass to replace version 1. The model to judge is picked beforehand on "choose" (450 studied messages): the kind of
practice with the best average over three random starts, then its best start. If the control kind (no new words) wins,
more words were not the reason. Usage: python compare_v2.py old.jsonl new.jsonl"""
import json, sys
from math import comb
A, B = [[json.loads(x) for x in open(f, encoding="utf-8")] for f in sys.argv[1:3]]; assert [x["message"] for x in A] == [x["message"] for x in B]
g, l = sum(b["ok_after"] > a["ok_after"] for a, b in zip(A, B)), sum(b["ok_after"] < a["ok_after"] for a, b in zip(A, B)); n = g + l
luck = min(1, 2 * sum(comb(n, i) for i in range(min(g, l) + 1)) / 2 ** n) if n else 1; sil = [sum(not x["ok_after"] and not x["flagged_after"] for x in X) for X in (A, B)]; shown = [sum(not x["flagged_after"] for x in X) for X in (A, B)]
print(json.dumps(dict(of=len(A), right=[sum(x["ok_after"] for x in X) for X in (A, B)], right_without_copy_fix=[sum(x["ok_before"] for x in X) for X in (A, B)], gained=g, lost=l, luck=round(luck, 5), unwarned_wrong=sil, shown_without_warning=shown)))
print("mark 1", "PASS" if g > l and luck < .05 else "FAIL", "| mark 2", "PASS" if sil[1] < sil[0] else "FAIL")
