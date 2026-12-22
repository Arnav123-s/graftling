"""Can the 'same learning signal' check fail? Compare against deliberately different work."""
import sys; sys.argv = ["x", sys.argv[1], "-1"]          # -1 rounds: load everything, time nothing
src = open("speed.py", encoding="utf-8").read().split("T = {k: []")[0]; exec(src)
for p_ in m.parameters():
    if p_.requires_grad: p_.data += torch.randn_like(p_) * 0.01      # move off the starting point, where half the signal is zero
gap = lambda a, b: ((a - b).norm() / a.norm()).item()
l1, g1 = grads(full); l2, g2 = grads(answer_only)
def off_by_one(b): return answer_only((b[0], torch.roll(b[1], 1, 1), b[2]))
l3, g3 = grads(off_by_one)
print(f"signal size {g1.norm():.3f}, nonzero {(g1 != 0).float().mean():.0%} | same method gap {gap(g1, g2):.1e} | deliberately wrong version gap {gap(g1, g3):.1e}")
