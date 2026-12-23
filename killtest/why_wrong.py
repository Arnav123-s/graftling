"""Sort every model's mistakes by type. Usage, from this folder: python why_wrong.py"""
import json,sys,collections,re
import task
D=task.make("choose",0,0); n=lambda s:" ".join(s.split()).casefold(); X={}
for L in ["v1"]+[f"{k}-{i}" for k in("control","more","words","real","phrases","both") for i in(1,2,3)]:
    R=[json.loads(l) for l in open(f"results/copy-words-{L}-choose-0.jsonl",encoding="utf-8")]; X[L]=R; c=collections.Counter()
    for r,x in zip(R,D):
        assert r["message"]==x["message"]; 
        if r["ok_after"]: continue
        a=n(r["new"]); w=n(r["want"]); aw,ww=a.split(),w.split(); m=re.findall(r"\w+",r["message"].lower())
        if a==w: c["time/day only"]+=1
        elif w in a: c["title: extra words"]+=1
        elif a and a in w: c["title: missing words"]+=1
        elif all(t in m or t=="with" for t in re.findall(r"\w+",a)): c["title: wrong words of message"]+=1
        else: c["title: word not in message"]+=1
    print(L.ljust(10),sum(c.values()),dict(c), "by set",[sum(r["ok_after"] for r in R[i:j]) for i,j in((0,100),(100,250),(250,450))])
for L in ("words-3","words-2"):
    print("==",L); k=0
    for r,v in zip(X[L],X["v1"]):
        if not r["ok_after"] and v["ok_after"] and k<16: k+=1; print("  ",r["message"],"| got:",r["new"],"| want:",r["want"], "" if n(r["new"])!=n(r["want"]) else "(TIME/DAY)")
