#!/bin/bash
# One-time setup for Windows 10/11 (Git Bash) or Linux. Needs `uv`, `git` and `curl`. Downloads about 0.6 GB into one folder; delete it to uninstall.
# bash setup.sh           everything needed to grow a child
# bash setup.sh --ready   also downloads our finished calendar child (145 MB), so you can use the app without growing one
set -e; H=${GRAFTLING_HOME:-$HOME/.graftling}; mkdir -p "$H/model" "$H/llamacpp/bin" "$H/work"; TAG=b13595
if command -v cygpath >/dev/null; then H=$(cygpath -m "$H"); PY=$H/env/Scripts/python.exe; Z=llama-$TAG-bin-win-cpu-x64.zip; SUM=0694c67b00dde53f8db856474cae4b45ae7619bb25dbec16a10dabc540c98a7f
elif [ "$(uname -sm)" = "Linux x86_64" ]; then PY=$H/env/bin/python; Z=llama-$TAG-bin-ubuntu-x64.tar.gz; SUM=a7a16bb3e3af3a8a4e88c279bc6b7edcb3de1b3d1246dc021cc6a6b147eb03fc
else echo "Sorry, setup only knows Windows and 64-bit Linux so far."; exit 1; fi
[ -e "$PY" ] || uv venv -q --python 3.13 "$H/env"
uv pip install -q --python "$PY" "torch==2.16.0+cpu" --index-url https://download.pytorch.org/whl/cpu
uv pip install -q --python "$PY" transformers==5.27.1 peft==0.22.0 gguf==0.19.0 numpy==2.5.5 sentencepiece psutil
REV=12fd25f77366fa6b3b4b768ec3050bf629380bac
for f in config.json generation_config.json special_tokens_map.json tokenizer_config.json tokenizer.json vocab.json merges.txt model.safetensors; do
  curl -sSfL --retry 3 -o "$H/model/$f" "https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/resolve/$REV/$f"; done
echo "5af571cbf074e6d21a03528d2330792e532ca608f24ac70a143f6b369968ab8c *$H/model/model.safetensors" | sha256sum -c -
curl -sSfL --retry 3 -o "$H/llamacpp/$Z" "https://github.com/ggml-org/llama.cpp/releases/download/$TAG/$Z"
echo "$SUM *$H/llamacpp/$Z" | sha256sum -c -
case $Z in *.zip) unzip -qo "$H/llamacpp/$Z" -d "$H/llamacpp/bin";; *) tar xzf "$H/llamacpp/$Z" -C "$H/llamacpp/bin" --strip-components=1;; esac
[ -d "$H/llamacpp/src" ] || git clone -q -c advice.detachedHead=false --depth 1 --branch $TAG --filter=blob:none --sparse https://github.com/ggml-org/llama.cpp "$H/llamacpp/src"
git -C "$H/llamacpp/src" sparse-checkout set conversion gguf-py
if [ "$1" = "--ready" ]; then G=graftling-calendar-v1.1-Q8_0.gguf
  curl -sSfL --retry 3 -o "$H/work/$G" "https://github.com/Arnav123-s/graftling/releases/download/v1.1.0/$G"
  echo "f6b2ffb7c08130838437fae9dbb15b718e71da432759e84a5c0d81888c552721 *$H/work/$G" | sha256sum -c -; fi
echo "ready: $H"
