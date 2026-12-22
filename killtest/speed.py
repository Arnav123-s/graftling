"""Time each speed fix on the same 8 examples, taking turns so background noise hits all of them. Trains nothing that is kept."""
import json, statistics as st, sys, time, psutil, torch
import torch.nn.functional as F
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer
import task
M = sys.argv[1]; rounds = int(sys.argv[2]); psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
tok = AutoTokenizer.from_pretrained(M); torch.manual_seed(0)
m = get_peft_model(AutoModelForCausalLM.from_pretrained(M, dtype=torch.float32), LoraConfig(r=8, lora_alpha=16, lora_dropout=0.0, task_type="CAUSAL_LM",
    target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "up_proj", "down_proj", "gate_proj"])); m.train()
SHORT = "Message to calendar entry:"
J = lambda a: json.dumps(a); C = lambda a: f'{a["title"]} | {a["day"]} | {a["time"]}'
def batch(system, fmt):
    rows = []
    for x in task.make("practice", 8, 0):
        q = tok(tok.apply_chat_template([{"role": "system", "content": system}, {"role": "user", "content": x["message"]}], tokenize=False, add_generation_prompt=True), add_special_tokens=False)["input_ids"]
        y = tok(fmt(x["answer"]) + "<|im_end|>", add_special_tokens=False)["input_ids"]; rows.append((q + y, [-100] * len(q) + y))
    L = max(len(a) for a, _ in rows); pad = lambda v, f: torch.tensor([z + [f] * (L - len(z)) for z in v])
    lab = pad([b for _, b in rows], -100); return pad([a for a, _ in rows], tok.pad_token_id), lab, pad([[1] * len(a) for a, _ in rows], 0)
def full(b): return m(input_ids=b[0], attention_mask=b[2], labels=b[1]).loss
def answer_only(b):
    base = m.get_base_model(); h = base.model(input_ids=b[0], attention_mask=b[2]).last_hidden_state[:, :-1]; t = b[1][:, 1:]; k = t != -100
    return F.cross_entropy(base.lm_head(h[k]).float(), t[k])
now, short, both = batch(task.SYSTEM, J), batch(SHORT, J), batch(SHORT, C)
V = {"as now (6 threads)": (now, full, 6), "8 threads": (now, full, 8), "4 threads": (now, full, 4), "score answer only": (now, answer_only, 6),
     "short instruction": (short, full, 6), "all three savings": (both, answer_only, 6)}
def grads(f):
    m.zero_grad(); l = f(now); l.backward(); return l.item(), torch.cat([p.grad.flatten() for p in m.parameters() if p.grad is not None])
(l1, g1), (l2, g2) = grads(full), grads(answer_only)
print(f"same learning signal? loss {l1:.6f} vs {l2:.6f}, largest relative gradient gap {((g1 - g2).norm() / g1.norm()).item():.1e}", flush=True)
T = {k: [] for k in V}
for r in range(rounds + 1):
    for k in (list(V) if r % 2 else list(V)[::-1]):
        b, f, n = V[k]; torch.set_num_threads(n); m.zero_grad(); t = time.perf_counter(); f(b).backward()
        if r: T[k].append(time.perf_counter() - t)      # round 0 is warm-up
base = st.median(T["as now (6 threads)"])
for k, v in T.items(): print(f"{k:22} {st.median(v):6.2f}s  (range {min(v):.2f}-{max(v):.2f})  {base / st.median(v):.2f}x  tokens/example {V[k][0][2].sum().item() / 8:.0f}")
open("runs.jsonl", "a").write(json.dumps(dict(kind="speed", when=time.strftime("%F %T"), rounds=rounds, seconds={k: [round(x, 3) for x in v] for k, v in T.items()})) + "\n")
