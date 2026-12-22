#!/bin/bash
# One-time setup (Windows 10/11, Git Bash, needs `uv` and `git`). Downloads about 0.6 GB into one folder; delete it to uninstall.
set -e; H=${GRAFTLING_HOME:-$HOME/.graftling}; mkdir -p "$H/model" "$H/llamacpp/bin"; H=$(cygpath -m "$H"); TAG=b13595
uv venv -q --python 3.13 "$H/env"
uv pip install -q --python "$H/env" "torch==2.16.0+cpu" --index-url https://download.pytorch.org/whl/cpu
uv pip install -q --python "$H/env" transformers==5.27.1 peft==0.22.0 gguf==0.19.0 numpy==2.5.5 sentencepiece psutil
REV=12fd25f77366fa6b3b4b768ec3050bf629380bac
for f in config.json generation_config.json special_tokens_map.json tokenizer_config.json tokenizer.json vocab.json merges.txt model.safetensors; do
  curl -sSfL --retry 3 -o "$H/model/$f" "https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/$REV/$f"; done
echo "5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c *$H/model/model.safetensors" | sha256sum -c -
Z=llama-$TAG-bin-win-cpu-x64.zip; curl -sSfL --retry 3 -o "$H/llamacpp/$Z" "https://github.com/ggml-org/llama.cpp/releases/download/$TAG/$Z"
echo "0694c67b00dde53f8db856474cae4b45ae7619bb25dbec16a10dabc540c98a7f *$H/llamacpp/$Z" | sha256sum -c -
unzip -qo "$H/llamacpp/$Z" -d "$H/llamacpp/bin"
[ -d "$H/llamacpp/src" ] || git clone -q -c advice.detachedHead=false --depth 1 --branch $TAG --filter=blob:none --sparse https://github.com/ggml-org/llama.cpp "$H/llamacpp/src"
git -C "$H/llamacpp/src" sparse-checkout set conversion gguf-py; echo "ready: $H"
