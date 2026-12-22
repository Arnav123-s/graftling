# Graftling 🌱

**A small AI that lives on your own device, learns one job, and shares what it learned.**

1. **You** say what you want and show examples.
2. **Graftling** takes a small free AI model and trains it on your laptop.
3. **It tests the result** on questions the model has never seen, and keeps it only if it's better.
4. **You use it** privately, offline and for free.
5. **You share the recipe** if you want to, never your data. The next person starts from your success instead of from zero.

Gardeners graft a small new shoot onto a strong root. Graftling adds a small trained piece to an existing open model in the same way.

> **Version 1 is an early experiment:** one job, one laptop, one run per result. Today steps 2 to 4 work for one built-in job, making calendar entries. Please don't rely on it for anything important.

**The goal:** nobody should need a powerful computer, a big budget or AI knowledge to have a good AI for the things they do every day. **Your device doesn't grow. The shared knowledge does.**

| Part of the idea | Status |
|---|---|
| Train and run a small AI on an ordinary laptop | Works for one job |
| A simple page to use it | First version |
| Recipes, including failures | Started; nobody else has reproduced one yet |
| Models that keep improving by themselves | Next |
| Your own job from your own examples | Planned |
| Skills that join together | Planned |

## What works so far

**The job:** turn a messy message into a calendar entry.

    dinner w/ Sam fri 7ish   ->   dinner with Sam, Friday, 19:00

A 135-million-parameter model, trained on a laptop with 16 GB of memory and no NVIDIA card:

| | 100 messages we studied | **150 fresh messages** |
|---|---|---|
| Untrained model | 0% | not run |
| Simple rules without AI, to check that AI is needed | 49% | 45% |
| Trained, little variety in practice | 81% | 51% |
| **Trained, varied practice** | **96%** | **79%** |

**Trust the 79%.** The fresh messages use wording, names and activities that no model had seen.

- **Practice variety mattered most.** Same steps, same number of examples, only more varied.
- **Checkable promises help.** The title, day and time must come from the message, or the app says "please check". On fresh messages this caught 26 of 32 mistakes, blocked no right answers, and 95% of the answers let through were right.
- **Promises don't rescue a weak model.** They caught only 31 of the older model's 73 mistakes.
- **Cost:** about 37 minutes of training while the laptop did other work, and a 145 MB model.

## What didn't work

| Idea | Speed per step | Right, of 100 studied | Verdict |
|---|---|---|---|
| Compute predictions only for the answer | 1.33x | same learning signal | Kept |
| Also shorten the instruction | 2.56x | 65, against 81 | Failed |
| Also use a shorter answer format | 3.50x | 71, against 81 | Not clear |
| The same, with varied practice | 3.50x | 70, against 96 | Failed its pass mark |
| Let simple rules set the day and time, and the model the title | | 80% on fresh, against 79% | No real gain |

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
bash grow.sh my-first-child --data varied
```

Then double-click **Start Graftling.bat**. A page opens in your browser: paste a message, check the entry, and save it as a calendar file. Everything stays on your computer.

`grow.sh` trains for 200 steps and then scores the result. Expect roughly 20 to 40 minutes on a laptop like ours. Training saves its progress and stops itself if it runs out of its time, memory or battery allowance.

## Honest limits

- **Not yet compared with a ready-made model and a good prompt.** That is the next big test. The simple rules were also written quickly and could be improved. If Graftling loses it, training isn't worth the effort for this job.
- One run per result. Two repeats with different random starts are still to come.
- All messages are made up, and the same author wrote the practice and the fresh ones. Real ones will be messier.
- The fresh messages have now been looked at too, so the final exam will need new ones.
- "Generations" of children and shared lessons are **ideas we plan to test**, not results.

## Where it's going

1. **Self-improving models:** grow several children from the best model, keep a real winner, repeat. It must beat the same training time spent without a family tree, or we drop the idea.
2. Compare with a ready-made small model and a good prompt.
3. Let anyone bring their own job, with 10 examples and plain questions.
4. Test whether shared recipes save work on a second job.
5. Use [MLflow](https://github.com/mlflow/mlflow) and Databricks Free Edition to keep the family tree and compare recipes. Graftling will always work without them.

**Rules we won't break:** no model spreads by itself, you approve every change, everything can be undone, and nobody owns the library.

## Related work

Google Research's [Model Specializer](https://research.google/blog/beyond-the-bottleneck-rapid-ai-prototyping-with-model-specializer/) (December 2026) turns a dataset and a goal in plain words into a tuned model, and it is far ahead of us on automation. We share the aim, and Graftling focuses on tiny models that train and run on your own computer.

[Mobile AI Factory](https://github.com/evanly-gh/SLM_Factory) also trains, shrinks and tests small models for phones, and goes much further than we do. Its launch scripts ask for two data-centre GPUs. Graftling explores what is possible on an ordinary laptop, with recipes shared between people.

Built with [SmolLM2](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), [llama.cpp](https://github.com/ggml-org/llama.cpp), [PEFT](https://github.com/huggingface/peft) and [Transformers](https://github.com/huggingface/transformers). Much of the code and text was written with Claude, an AI assistant.

## Licence

[Apache-2.0](LICENSE). The model and tools it downloads have their own licences.
