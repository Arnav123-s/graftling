"""Train small add-on layers (LoRA) on this PC. Stops itself at the step, time or memory limit."""
import argparse, json, os, random, time, psutil, torch
from pathlib import Path
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer
import task
p = argparse.ArgumentParser()
p.add_argument("--model", required=True); p.add_argument("--out"); p.add_argument("--n", type=int, default=1000)
p.add_argument("--data", default="practice", help="practice, varied, wild, mixed, or a .json file of examples"); p.add_argument("--start", help="grow from this saved child instead of from the plain root"); p.add_argument("--short", action="store_true"); p.add_argument("--fmt", choices=["json", "compact"], default="json"); p.add_argument("--epochs", type=int, default=3); p.add_argument("--batch", type=int, default=8)
p.add_argument("--lr", type=float, default=1e-3); p.add_argument("--rank", type=int, default=8); p.add_argument("--seed", type=int, default=0)
p.add_argument("--threads", type=int, default=6); p.add_argument("--warm", type=int, default=5)
p.add_argument("--save-at", type=int, nargs="*", default=[]); p.add_argument("--max-steps", type=int); p.add_argument("--max-seconds", type=float, default=3 * 3600); p.add_argument("--max-gb", type=float, default=8)
a = p.parse_args()
me = psutil.Process(); gentle = bool(os.environ.get("GRAFTLING_GENTLE")); me.nice(getattr(psutil, "IDLE_PRIORITY_CLASS" if gentle else "BELOW_NORMAL_PRIORITY_CLASS", 19 if gentle else 5)); dev = "cuda" if torch.cuda.is_available() else "cpu"
def peak(): m = me.memory_info(); return getattr(m, "peak_wset", m.rss)
def battery():
    try: return psutil.sensors_battery()
    except (AttributeError, OSError): return None          # a computer without a battery
free = psutil.virtual_memory().available / 1e9; need = float(os.environ.get("GRAFTLING_NEED_GB", 3))
if gentle and free < need: raise SystemExit(f"Not started: only {free:.1f} GB of memory is free, and growing gently needs about {need:g} GB. Close some programs and try again.")
torch.set_num_threads(a.threads); torch.manual_seed(a.seed); t0 = time.time()
tok = AutoTokenizer.from_pretrained(a.model)
model = AutoModelForCausalLM.from_pretrained(a.model, dtype=torch.float32)
if a.start: from peft import PeftModel; model = PeftModel.from_pretrained(model, a.start, is_trainable=True)
else: model = get_peft_model(model, LoraConfig(r=a.rank, lora_alpha=2 * a.rank, lora_dropout=0.0, task_type="CAUSAL_LM",
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "up_proj", "down_proj", "gate_proj"])); model.train()
model.to(dev)
def encode(ex):
    if "reply" in ex:          # any other job, from teach.py
        q = tok(f"<|im_start|>system\n{ex['system']}<|im_end|>\n<|im_start|>user\n{ex['message'].replace('<|', '< |')}<|im_end|>\n<|im_start|>assistant\n", add_special_tokens=False)["input_ids"]; y = tok(ex["reply"] + "<|im_end|>", add_special_tokens=False)["input_ids"]; return q + y, [-100] * len(q) + y
    q = tok.apply_chat_template(task.messages(ex, a.short), tokenize=False, add_generation_prompt=True)
    q = tok(q, add_special_tokens=False)["input_ids"]; y = tok(task.write(ex["answer"], a.fmt) + "<|im_end|>", add_special_tokens=False)["input_ids"]
    return q + y, [-100] * len(q) + y          # learn only from the answer, not the question
def examples():
    if a.data.endswith(".json"): return json.load(open(a.data, encoding="utf-8"))
    if a.data == "mixed": return task.make("varied", a.n // 2, a.seed) + task.make("wild", a.n - a.n // 2, a.seed)
    return task.make(a.data, a.n, a.seed)
if a.data == "words": task.use_words(a.model)
data = [encode(x) for x in examples()]
total = a.epochs * -(-len(data) // a.batch); stop = min(total, a.max_steps or total)
opt = torch.optim.AdamW([q for q in model.parameters() if q.requires_grad], lr=a.lr)
sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 10) * max(0.05, 1 - s / total))
paused, top = 0.0, 0
def wait_for_benchmarks():
    """Give the processor back while the owner's own benchmark runs."""
    global paused; t = time.time()
    while any((q.info["name"] or "").lower() == "llama-bench.exe" for q in psutil.process_iter(["name"])): time.sleep(5)
    if time.time() - t > 5: paused += time.time() - t; print(f"paused {time.time() - t:.0f}s for llama-bench", flush=True)
r, step, losses, times, why = random.Random(a.seed), 0, [], [], "finished"
while step < stop:
    r.shuffle(data)
    for i in range(0, len(data), a.batch):
        wait_for_benchmarks(); t = time.time(); b = data[i:i + a.batch]; L = max(len(x) for x, _ in b)
        ids = torch.tensor([x + [tok.pad_token_id] * (L - len(x)) for x, _ in b], device=dev); lab = torch.tensor([y + [-100] * (L - len(y)) for _, y in b], device=dev)
        # work out word predictions only where there is an answer to learn from (same result, less arithmetic)
        base = model.get_base_model(); keep = lab[:, 1:] != -100
        h = base.model(input_ids=ids, attention_mask=(torch.arange(L)[None] < torch.tensor([len(x) for x, _ in b])[:, None]).long().to(dev)).last_hidden_state[:, :-1][keep]
        loss = torch.nn.functional.cross_entropy(base.lm_head(h), lab[:, 1:][keep])
        loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step(); opt.zero_grad()
        bat = battery(); step += 1; losses.append(loss.item()); times.append(time.time() - t); gb = peak() / 1e9
        if step % 25 == 0: print(f"step {step}/{total} loss {sum(losses[-25:]) / 25:.3f} {sum(times[-25:]) / 25:.2f}s/step peak {gb:.2f} GB battery {bat.percent if bat else None}%", flush=True)
        if a.out and step in a.save_at: model.save_pretrained(f"{a.out}/step-{step}"); print("saved step", step, flush=True)
        if bat and bat.power_plugged:
            top = max(top, bat.percent)
            if bat.percent <= top - 3: why = "STOPPED: battery draining while plugged in"
        elif bat:
            top = 0          # start the comparison again after being unplugged
            if bat.percent < 15: why = "STOPPED: battery low"
        if gb > a.max_gb: why = "STOPPED: memory limit"
        if time.time() - t0 - paused > a.max_seconds: why = "STOPPED: time limit"
        if step >= stop or why != "finished": break
    if why != "finished": break
s = sorted(times[a.warm:]) or times; mean = sum(s) / len(s)
rec = dict(kind="train", device=dev, start=Path(a.start).parent.name if a.start else None, data=a.data, short=a.short, fmt=a.fmt, when=time.strftime("%F %T"), why=why, steps=step, total_steps=total, batch=a.batch, n=a.n, epochs=a.epochs, seed=a.seed, lr=a.lr, rank=a.rank,
    threads=a.threads, gentle=gentle, mean_tokens=round(sum(len(x) for x, _ in data) / len(data), 1), sec_per_step=round(mean, 3), slowest_tenth=round(s[int(.9 * len(s))], 3),
    predicted_full_minutes=round(mean * total / 60, 1), predicted_worst_minutes=round(s[int(.9 * len(s))] * total / 60, 1), peak_gb=round(peak() / 1e9, 2),
    loss_first=round(sum(losses[:5]) / len(losses[:5]), 3), loss_last=round(sum(losses[-5:]) / len(losses[-5:]), 3), seconds=round(time.time() - t0, 1), paused_seconds=round(paused, 1), battery=not battery().power_plugged if battery() else None)
print(json.dumps(rec, indent=1)); open("runs.jsonl", "a").write(json.dumps(rec) + "\n")
if a.out: model.save_pretrained(f"{a.out}/step-{step}"); print("saved step", step)   # also saved when a limit stops the run
