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
$P ../app/test_try.py; for t in task loop_data everyday family; do $P test_$t.py; done; $P test_words.py ~/.graftling/model
```
Run the app with `$P ../app/try.py`. Grow a child with `bash grow.sh NAME`.

For `real_words.py`, get `train.jsonl` from https://github.com/pswietojanski/slurp at commit `8eb16545762be97ace75334109d73824217311f1`, folder `dataset/slurp`. Use `--skip 320` or more for requests nobody has looked at yet.

## Next steps
1. Read dates such as "march fifth" and "the thirteenth" in `app/try.py`. No training needed.
2. Repeating events ("every Tuesday"), and "next Saturday" against "this Saturday".
3. The teacher: someone names a job or drops in a file, answers a few plain questions, checks about 10 examples, and gets a small AI with an honest score. The exam uses the person's own examples, which the teacher never sees. First test: one new job, with fixed written teacher steps.
4. Compare with a ready-made small model and a good prompt.
5. Repeat the winning recipe on an ordinary laptop.
