#!/bin/bash
# Grow one child: train -> merge -> shrink -> run -> score.   Usage: bash grow.sh NAME   (best recipe so far)   or with your own settings: bash grow.sh NAME --data varied
# Gentle by default: 2 processor threads at the lowest priority, so the computer stays usable. In a hurry? FAST=1 bash grow.sh NAME
set -e; cd "$(dirname "$0")"; H=${GRAFTLING_HOME:-$HOME/.graftling}; PY=$H/env/bin/python; if command -v cygpath >/dev/null; then H=$(cygpath -m "$H"); PY=$H/env/Scripts/python.exe; fi; W=$H/work; N=${1:?give the child a name}; shift
export PYTHONUTF8=1 HF_HUB_DISABLE_PROGRESS_BARS=1; if [ $# = 0 ]; then set -- --data phrases --n 3200 --epochs 1 --seed 1; STEPS=${STEPS:-400}; fi; STEPS=${STEPS:-200}; CHECK=${CHECK:-100}
if [ -n "$FAST" ]; then T=6; else T=2; export GRAFTLING_GENTLE=1; fi
"$PY" train.py --model "$H/model" --out "$W/$N" --max-steps "$STEPS" --threads "$T" --max-seconds "${MAX_SECONDS:-21600}" "$@" | tee "train-$N.log"
grep -q '"why": "finished"' "train-$N.log" || { echo "stopped early; progress was saved, nothing scored"; exit 4; }
"$PY" merge.py "$H/model" "$W/$N/step-$STEPS" "$W/$N/merged"
S=(--threads "$T"); while [ $# -gt 0 ]; do case $1 in --short) S+=(--short);; --fmt) S+=(--fmt "$2"); shift;; esac; shift; done
"$PY" shrink_and_test.py --model "$W/$N/merged" --lcpp "$H/llamacpp" --work "$W" --label "$N" --n "$CHECK" "${S[@]}"
# Keep the finished child and its small trained piece. Remove this run's two big in-between copies (about 770 MB).
[ -s "$W/$N-Q8_0.gguf" ] && rm -rf "$W/$N/merged" "$W/$N-f16.gguf"; echo "Your child is ready: $W/$N-Q8_0.gguf"
