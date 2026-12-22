# Graftling 🌱

**Grow a small AI for one job, on the laptop you already own. Then pass on what worked, and what didn't.**

Gardeners graft a small new shoot onto a strong root. Graftling does the same with AI: it takes a small open model (the root), trains a small add-on for one job (the shoot), and tests it on *your* device.

> **Early experiment.** One job, one laptop, one run per result. There is no app yet. Please don't rely on it.

## Why

A big AI doesn't fit on an ordinary laptop. A small one fits, but it isn't good at much. Graftling's bet is that a small model can become good at **one** job, and that people can get there faster by sharing recipes instead of each starting from zero.

**Your device doesn't grow. The shared knowledge does.**

## What works so far

**The job:** turn a messy message into a calendar entry.

    dinner w/ Sam fri 7ish   ->   dinner with Sam | friday | 19:00

A 135-million-parameter model, trained on a laptop with 16 GB of memory and no NVIDIA card:

| Training steps | Fully right, out of 100 unseen messages |
|---|---|
| 0 | 0 |
| 20 | 22 |
| 40 | 48 |
| 100 | 77 |
| 200 | 81 |
| 375 | **82** |

- **Training:** 69 minutes, 2.9 GB of memory at its peak.
- **Finished model:** 145 MB. It used about 0.2 GB of memory and answered in about 0.8 seconds.

## What didn't work

| Idea | Speed per step | Fully right | Verdict |
|---|---|---|---|
| Original, 200 steps | 1x | 81 | |
| Compute predictions only for the answer | 1.33x | same learning signal | Kept |
| Also shorten the instruction | 2.56x | 65 | Failed |
| Also use a shorter answer format | 3.50x | 71 | Not clear yet |

**Being tested now:** whether more varied practice messages fix this. The pass marks were set before the run:

- **Variety helps** if a version beats its own low-variety twin with less than a 5% chance of luck.
- **The fastest version is worth keeping** if it ends no more than 5 answers behind the original trained on the same varied messages.

## Recipes

Every experiment becomes a small text file in [`recipes/`](recipes): the settings, the score, the device, and how sure we are. **Failures are kept too**, with what broke and what to try next.

- A recipe holds settings and measurements. It never holds your messages, and it isn't code.
- A result only counts as solid after someone else reproduces it. So far that number is **zero**, so you could be the first.

## Try it

Needs Windows 10 or 11, [Git Bash](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/). It downloads about 0.6 GB into one folder, `.graftling` in your home folder. Delete that folder to uninstall.

```bash
git clone https://github.com/Arnav123-s/graftling
cd graftling/killtest
bash setup.sh
bash grow.sh my-first-child
```

The last step trains for 200 steps and then scores the result. Expect roughly 20 to 40 minutes on a laptop like ours. Training saves its progress and stops itself if it runs out of its time, memory or battery allowance.

## Honest limits

- **Not yet compared with a ready-made model and a good prompt.** That is the next big test. If Graftling loses it, training isn't worth the effort for this job.
- All messages are made up. Real ones will be messier.
- We have studied the mistakes on these 100 messages, so they can guide choices but can't be the final exam.
- "Generations" of children and shared lessons are **ideas we plan to test**, not results.

## Where it's going

1. Beat a ready-made small model with a good prompt, or stop.
2. Test whether children grown from earlier winners beat the same amount of training from scratch. If not, drop the idea.
3. Test whether shared recipes save work on a second job.
4. Build a simple app that anyone can use.
5. Use [MLflow](https://github.com/mlflow/mlflow) and Databricks Free Edition to keep the family tree and compare recipes. Graftling will always work without them.

**Rules we won't break:** no model spreads by itself, you approve every change, everything can be undone, and nobody owns the library.

## Related work

[Mobile AI Factory](https://github.com/evanly-gh/SLM_Factory) also trains, shrinks and tests small models for phones, and goes much further than we do. Its launch scripts ask for two data-centre GPUs. Graftling explores what is possible on an ordinary laptop, with recipes shared between people.

Built with [SmolLM2](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), [llama.cpp](https://github.com/ggml-org/llama.cpp), [PEFT](https://github.com/huggingface/peft) and [Transformers](https://github.com/huggingface/transformers). Much of the code and text was written with Claude, an AI assistant.

## Licence

[Apache-2.0](LICENSE). The model and tools it downloads have their own licences.
