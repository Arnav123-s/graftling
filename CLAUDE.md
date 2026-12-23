# Working on Graftling

Notes for anyone, or any AI assistant, continuing this project. Read `README.md` first: it has the aim, the results and the failures.

## Rules
- Explain in plain, short words. The reader may not be technical.
- Default to little computing: gentle on an ordinary laptop. Cloud computers and Colab stay optional. Never spend money or buy credits.
- Look at real requests before writing practice, and try a small code fix before training.
- Report exact numbers, including what failed. Never call something better without a test it could have failed.
- Set the pass mark before a run. A sealed exam is opened once. `exam` and `exam2` are used up, and so is `train` of SLURP for final claims. SLURP `devel` and `test` are still sealed: don't read them while building.
- Don't mix scores from different computers: small rounding differences change a few answers.
- No personal details in code, results or commits. SLURP text is not copied into this repository.
- Keep GitHub updated with finished, tested work.

## Set up and check
```bash
cd killtest && bash setup.sh --ready
P=~/.graftling/env/bin/python            # on Windows: ~/.graftling/env/Scripts/python.exe
$P ../app/test_try.py; $P ../app/test_dates.py; $P ../app/test_make.py; for t in task loop_data everyday family; do $P test_$t.py; done; $P test_teach.py; $P test_words.py ~/.graftling/model
```
Run the app with `$P ../app/try.py`. Grow a child with `bash grow.sh NAME`.

For `real_words.py`, get `train.jsonl` from https://github.com/pswietojanski/slurp at commit `8eb16545762be97ace75334109d73824217311f1`, folder `dataset/slurp`. All 802 of its different calendar requests have now been looked at, so a new test on real wording needs another source, or opening a sealed part once.

## Next steps
1. The teacher (`killtest/teach.py`, with the page `app/make.py`, is the first version, and is the main goal: don't drift into polishing the calendar). Next: try it on Windows, make the exam fairer for small files (twice it was too small to prove a real lead), then a "writing" job, then fewer examples. The full aim: someone names a job or drops in a file, answers a few plain questions, checks about 10 examples, and gets a small AI with an honest score. The exam uses the person's own examples, which the teacher never sees. First test: one new job, with fixed written teacher steps.
2. Try growing from a larger model. Prompting Qwen3-0.6B lost to our trained small ones on three jobs (`recipes/versus-01-larger-ready-made-model.toml`), but training it hasn't been tried. New downloads need the owner's OK.
3. Repeat the winning recipe on an ordinary laptop.
