"""Fold a saved child's add-on layers into the base model, ready to shrink."""
import hashlib, sys, torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
base, child, out = sys.argv[1:4]
m = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32); mark = lambda m: {k: hashlib.sha256(v.contiguous().numpy()).digest() for k, v in m.state_dict().items()}; before = mark(m)  # fingerprints, not copies: saves memory
m = PeftModel.from_pretrained(m, child).merge_and_unload(); after = mark(m)
changed = sum(before[k] != after[k] for k in before)
assert changed, "the child is identical to its parent"
m.save_pretrained(out); AutoTokenizer.from_pretrained(base).save_pretrained(out); print(f"merged; {changed}/{len(before)} weight tables changed")
