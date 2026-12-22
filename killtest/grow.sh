#!/bin/bash
# Grow one child: train -> merge -> shrink -> run -> score.   Usage: bash grow.sh NAME [--data varied] [--short] [--fmt compact]
set -e; cd "$(dirname "$0")"; H=$(cygpath -m "${GRAFTLING_HOME:-$HOME/.graftling}"); PY=$H/env/Scripts/python.exe; W=$H/work; N=${1:?give the child a name}; shift
export PYTHONUTF8=1 HF_HUB_DISABLE_PROGRESS_BARS=1; STEPS=${STEPS:-200}; CHECK=${CHECK:-100}
"$PY" train.py --model "$H/model" --out "$W/$N" --max-steps "$STEPS" "$@" | tee "train-$N.log"
grep -q '"why": "finished"' "train-$N.log" || { echo "stopped early; progress was saved, nothing scored"; exit 4; }
"$PY" merge.py "$H/model" "$W/$N/step-$STEPS" "$W/$N/merged"
T=(); while [ $# -gt 0 ]; do case $1 in --short) T+=(--short);; --fmt) T+=(--fmt "$2"); shift;; esac; shift; done
"$PY" shrink_and_test.py --model "$W/$N/merged" --lcpp "$H/llamacpp" --work "$W" --label "$N" --n "$CHECK" "${T[@]}"
