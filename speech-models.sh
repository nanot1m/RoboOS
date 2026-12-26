#!/bin/zsh
set -eu
mkdir -p work/{asr,llm}
python3.13 -m venv work/speech
work/speech/bin/pip install -q faster-whisper==1.2.1 mlx-lm==0.32.2
for repo in Systran/faster-whisper-small mlx-community/Qwen3-4B-Instruct-2507-4bit; do
 if [[ "$repo" = Systran* ]]; then
  dest=work/asr
  files=(config.json tokenizer.json vocabulary.txt model.bin)
 else
  dest=work/llm
  files=(added_tokens.json chat_template.jinja config.json generation_config.json merges.txt model.safetensors.index.json special_tokens_map.json tokenizer.json tokenizer_config.json vocab.json model.safetensors)
 fi
 for f in $files; do
  if [[ ! -s "$dest/$f" ]]; then
   curl -fsSL --retry 3 "https://huggingface.co/$repo/resolve/main/$f?download=true" -o "$dest/$f.part"
   mv "$dest/$f.part" "$dest/$f"
  fi
 done
done
