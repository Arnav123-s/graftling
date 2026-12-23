# Graftling 🌱

**A small AI that lives on your own device, learns one job, and shares what it learned.**

1. **You** say what you want and show examples.
2. **Graftling** takes a small free AI model and trains it on your laptop.
3. **It tests the result** on questions the model has never seen, and keeps it only if it's better.
4. **You use it** privately, offline and for free.
5. **You share the recipe** if you want to, never your data. The next person starts from your success instead of from zero.

Gardeners graft a small new shoot onto a strong root. Graftling adds a small trained piece to an existing open model in the same way.

> **This is an early experiment:** one job and one laptop. It has two jobs so far: making calendar entries, and a first try at growing an AI from your own file. Please don't rely on it for anything important.

**The goal:** nobody should need a powerful computer, a big budget or AI knowledge to have a good AI for the things they do every day. **Your device doesn't grow. The shared knowledge does.**

| Part of the idea | Status |
|---|---|
| Train and run a small AI on an ordinary laptop | Works for one job |
| A simple page to use it | First version |
| Recipes, including failures | Started; nobody else has reproduced one yet |
| Models that keep improving by themselves | First try failed; the loop correctly kept the old model |
| Your own job from your own examples | First version, with a page. Works for two sorting jobs; writing needs more examples and checking |
| Skills that join together | Planned |

## The story so far

1. **Can a laptop train a small AI?** Yes, in about an hour the first time. But it got only 51% of new messages right.
2. **More varied practice** took that to 79%. This became version 1.
3. **Can it improve by itself?** We let models have "children" for three generations. None beat the parent, so the first try failed.
4. **Copying the title from the message** fixed many mistakes with no training at all.
5. **Random words** in practice made the model worse.
6. **More ways of saying things** made it better: 82% to 90% on a new sealed exam. This became version 1.1.

7. **Other people's words** showed two gaps that needed no training: spoken times ("two pm") and missing details.
8. **A new job from a file of examples** worked for the first time: 928 of 1,000 fresh requests sorted correctly.
9. **Dates and repeats** such as "march fifth" and "every tuesday" are now read by plain code, again with no training.

Each step used different test messages, so compare scores only within a step.

## Your own job, from your own file

Make a file with two columns, the message and the right answer. A few hundred lines is good; 40 is the minimum. In Excel or Google Sheets, save it as CSV. Set up first (see "Try it"), then double-click **Grow your own AI.bat**, or on Linux run `~/.graftling/env/bin/python app/make.py`.

A page opens. Drop in your file, check what it understood, say what the job is, and press **Grow my AI**. Then you see its score and can try it. We ran the page from start to end on Linux; **the page and the teacher haven't been run on Windows yet**.

If you prefer typed commands, from the `killtest` folder:

```bash
~/.graftling/env/bin/python teach.py grow my-examples.csv --name my-helper --job "Sort my messages by what they are about"
~/.graftling/env/bin/python teach.py ask my-helper "a new message"
~/.graftling/env/bin/python teach.py check my-helper      # the longer exam
```

On Windows, use `~/.graftling/env/Scripts/python.exe`. The teacher cleans your examples, hides some as an exam, grows a small AI on the rest, and compares it with a simple method that needs no AI. **If the small AI isn't clearly better, it tells you.** Your file and your AI stay on your computer.

**First new job:** sorting requests into 8 types, such as email, weather and travel. It practised on 300 examples for about 5 minutes on 2 processor threads.

| Messages it had never seen | Small AI | Simple method | |
|---|---|---|---|
| Its own hidden exam | 93 of 100 | 87 of 100 | **Missed the pass mark**: could be luck |
| Fresh requests | **462 of 500** | 393 of 500 | Passed |
| More fresh requests | **466 of 500** | 385 of 500 | Passed |

**Second new job:** does a calendar request add, look up or remove something? Half as many examples (150), grown through the page in about 4 minutes. Its own exam was too small to settle it (48 of 50, against 44), but on 500 fresh requests it got **462, against 436**.

**Too few examples for a clear answer?** Press **Check it properly**. It grows three more practice copies and hides a different part of your file each time, so every example becomes an exam question once. It takes about three times as long as growing did, and your own AI isn't changed.

| | First exam | Longer exam | True score, from 500 fresh messages |
|---|---|---|---|
| First job: small AI, simple method | 93, 87 of 100 (too close to call) | **375, 312 of 400** (clearly better) | 92%, 79% |
| Second job: small AI, simple method | 48, 44 of 50 (too close to call) | **190, 171 of 200** (clearly better) | 92%, 87% |

The longer exam came within 3 points of the true score each time. When we tried it with barely trained copies, it said the AI was worse, as it should.

If the two methods disagree, it says "please check". For the first job's last 500, that caught 24 of the 34 mistakes. Both jobs have short, similar messages from SLURP, so yours may score lower.

**Writing its own answer is harder.** We tried turning requests into tidy notes: "reschedule the party to thursday" becomes "event: party; date: thursday". The pass mark was 60% of whole notes exactly right, on 500 fresh messages each time:

| | Whole note exactly right |
|---|---|
| 300 practice examples | 272 of 500: **missed the pass mark** |
| Larger ready-made AI, shown 32 examples, same messages | 126 of 500 |
| **900 practice examples**, new messages | **330 of 500: passed** |
| The 300-example AI on those new messages | 265 of 500 |

So bring many examples for a writing job, and always check what it writes. It can miss a detail or give it the wrong name. Practice now gets longer by itself when you bring more examples.

## Why not just use a bigger ready-made AI?

We tried one: Qwen3-0.6B, over four times the size of ours (639 MB against 145 MB). It got no training, only good examples to copy, and we picked the number of examples that suited it best.

| Messages | Our small trained AI | Larger ready-made AI |
|---|---|---|
| Calendar exam | **272 of 300** | 214 |
| Sorting requests into 8 types | **462 of 500** | 400 |
| Add, look up or remove | **462 of 500** | 407 |

All three gaps are far too big to be luck. The larger one was slightly better at calendar titles (283 against 278). We tried only this one model, without its slower "thinking" mode; bigger ones may win.

## What works so far

**The job:** turn a messy message into a calendar entry.

    dinner w/ Sam fri 7ish   ->   dinner with Sam, Friday, 19:00

A 135-million-parameter model that runs on a laptop with 16 GB of memory and no NVIDIA card. Judged on **300 sealed messages**, opened once, through the app itself:

| | Right | Wrong without a warning |
|---|---|---|
| Version 1 model | 246 (82%) | 41 |
| **Version 1.1 model** | **270 (90%)** | **19** |

The new model fixed 40 entries and broke 16 (p = 0.002). The sealed messages use wording, names and activities that no model had practised on. They are still made up, so real messages may score lower.

**Is training worth it?** We gave the same starting model, untrained, up to 64 good examples to copy. Its best try used 16. On the same 300 messages, all run on one Linux computer:

| | Right | Wrong without a warning |
|---|---|---|
| Untrained, shown 16 examples | 103 | 58 |
| **Trained (version 1.1)** | **272** | **18** |

Simple rules without AI got 83. A larger ready-made model did better than 103, but still lost: see below.

**What helped:**

- **More ways of saying things.** 93 new phrasings raised the average over three tries. 318 new activities didn't.
- **Copying the title.** If a title has a word you never wrote, the model writes it again and may only copy from your message. On 200 other new messages this took version 1 from 145 right to 163, and broke none. The entry still says "please check".
- **Checkable promises.** The title, day and time must come from the message, or the app says "please check". Mistakes made of your own words can still slip through.

**Requests written by other people.** We tried 120 voice-assistant requests from [SLURP](https://github.com/pswietojanski/slurp) that we hadn't looked at. The app now reads spoken times such as "two thirty pm", and leaves the day or time blank if you didn't give one. The model is the same:

| | Before | Now |
|---|---|---|
| Fully right, of 14 complete requests | 10 | **13** |
| Shown without a warning, of those 14 | 0 | **12** (1 wrong) |
| Made up a missing day or time, of 102 | 101 | **9** |

These are small numbers, and SLURP doesn't say what a title should be, so "right" means the day, the time, and a title containing the labelled event.

**Dates and repeats.** Then we tried 182 more SLURP requests, again unseen, with the code frozen first. Version 1.1 is unchanged; plain code does the reading:

| | Before | Now |
|---|---|---|
| Clear dates right, such as "march fifth" or "the thirteenth" | 0 of 23 | **23 of 23** |
| Clear repeats right, such as "every friday" | 0 of 11 | **10 of 11** |

It missed "daily at eleven", and it quietly turned "every second friday of the month" into every two weeks. Both were fixed after this test. If a date has two fair readings, such as "next saturday" or 3/5, the app picks one and says "please check". It can't yet write an end date for a repeat, so it warns you.

Average right out of 450 messages we had already studied, with three random starts per kind:

| Practice | Average | Each try |
|---|---|---|
| **New phrasings** | **403** | 409, 394, 407 |
| New phrasings and new activities | 399 | 394, 406, 396 |
| Old practice, same amount of training | 389 | 377, 404, 385 |
| New activities | 388 | 399, 380, 386 |
| Titles made of random words | 336 | 366, 321, 321 |

The version 1 model scored 393. It learned from 1,000 examples in about 37 minutes on the laptop. The version 1.1 model learned from 3,200 examples on a rented graphics card (Google Colab) in about 2 minutes, and **training it on a laptop hasn't been repeated yet**.

Earlier results: on 150 fresh messages, simple rules without AI got 45%, the first model 51%, and version 1 without the copying fix 79%.

## What didn't work

**Self-improving family, first try: failed.** Three generations of children, nine in all, never beat their parent. Training the same model for 520 more steps on similar practice made it worse, from 254 right to 218 of 300 on a sealed exam.

**Random words: failed.** Titles made of random words taught the model to copy better, but it lost its sense of what an activity is.

**Speed ideas:**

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

Needs Windows 10 or 11 with [Git Bash](https://git-scm.com/downloads), or 64-bit Linux, and [uv](https://docs.astral.sh/uv/). It downloads about 0.6 GB into one folder, `.graftling` in your home folder. On Linux the folder then takes about 1.5 GB of disk. Delete it to uninstall.

```bash
git clone https://github.com/Arnav123-s/graftling
cd graftling/killtest
bash setup.sh --ready
```

That includes our finished calendar child (145 MB), so you can use it straight away. To grow your own instead, run `bash setup.sh` and then `bash grow.sh my-first-child`.

Then double-click **Start Graftling.bat**, or on Linux run `~/.graftling/env/bin/python ../app/try.py`. A page opens in your browser: paste a message, check the entry, and save it as a calendar file. Everything stays on your computer.

**Growing is gentle by default.** It uses 2 processor threads at the lowest priority and about 2.6 GB of memory, so you can keep using your computer. It won't start if memory is too low, it saves its progress if it reaches its time, memory or battery limit, and it removes its own large temporary files.

| Your choice | How | Expected time |
|---|---|---|
| **Gentle** (default) | `bash grow.sh my-first-child` | about 80 to 90 minutes on our laptop, estimated from a short run |
| Faster, but the computer may feel slow | `FAST=1 bash grow.sh my-first-child` | about 45 to 80 minutes, estimated from earlier runs |
| Shorter, with the older version 1 recipe | `bash grow.sh my-first-child --data varied` | about half as many steps |
| Cloud computer, such as Google Colab | Optional and never needed. `train.py` uses an NVIDIA graphics card if it finds one, but there is no ready-made Colab page yet | about 2 minutes of training for us |

**On Linux:** we ran the setup, the tests, the app and a 6-step practice run of growing from start to end, on one cloud computer. That short run used 3.4 GB of memory. A full run on Linux hasn't been tried yet.

## Honest limits

- **Compared with only one larger ready-made model** (Qwen3-0.6B). A model of 1 to 2 GB can still run on many laptops and hasn't been tried. The simple rules were also written quickly and could be improved.
- The practice comparison has three random starts per kind, but only one model per version took the sealed exam. Older results are single runs.
- The exam messages are made up, and the same author wrote the practice and the fresh ones. The SLURP requests were spoken to an assistant, so neither set is quite like messages between friends.
- Both sealed exams have now been used, so the next version needs a new one.
- Most mistakes left are titles built from the wrong words, such as "rain" for "looks like rain but bingo is going ahead". The rest guess morning or afternoon wrongly.
- Shared lessons helping someone else is still **an idea we plan to test**, not a result.

## Where it's going

1. **Self-improving models, second try:** let the loop change the *kind* of practice, not only repeat it. It must beat the same training without a family tree, or we drop the idea.
2. Test whether starting from a larger model gives a better small AI, and what it costs in time and memory.
3. Bring your own job with fewer examples: about 10, and plain questions.
4. Test whether shared recipes save work on a second job.
5. Use [MLflow](https://github.com/mlflow/mlflow) and Databricks Free Edition to keep the family tree and compare recipes. Graftling will always work without them.

**Rules we won't break:** no model spreads by itself, you approve every change, everything can be undone, and nobody owns the library.

## Related work

Google Research's [Model Specializer](https://research.google/blog/beyond-the-bottleneck-rapid-ai-prototyping-with-model-specializer/) (December 2026) turns a dataset and a goal in plain words into a tuned model, and it is far ahead of us on automation. We share the aim, and Graftling focuses on tiny models that train and run on your own computer.

[Mobile AI Factory](https://github.com/evanly-gh/SLM_Factory) also trains, shrinks and tests small models for phones, and goes much further than we do. Its launch scripts ask for two data-centre GPUs. Graftling explores what is possible on an ordinary laptop, with recipes shared between people.

Tested with [SLURP](https://github.com/pswietojanski/slurp) (Bastianelli, Vanzo, Swietojanski and Rieser, 2020; text under CC BY 4.0), which is not included here.

Built with [SmolLM2](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct), [llama.cpp](https://github.com/ggml-org/llama.cpp), [PEFT](https://github.com/huggingface/peft) and [Transformers](https://github.com/huggingface/transformers). Much of the code and text was written with Claude, an AI assistant.

## Licence

[Apache-2.0](LICENSE). The model and tools it downloads have their own licences.
