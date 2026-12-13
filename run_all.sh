#!/usr/bin/env bash
# Skill graduation lab: one command on an Apple Silicon Mac.
# 1) generate data  2) LoRA-train a small model with MLX  3) serve base + tuned
# 4) score base, tuned and Claude on the template test set and the hand-written wild set
#
# Env overrides:
#   BASE_MODEL   default mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit
#   ITERS        default 600
#   CLAUDE_MODEL default empty (your Claude Code default)
#   SKIP_CLAUDE=1 to skip the Claude arm (it uses your subscription)
set -euo pipefail
cd "$(dirname "$0")"

BASE_MODEL="${BASE_MODEL:-mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit}"
ITERS="${ITERS:-600}"

if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
pip install -q -U mlx-lm

echo "== 1. data"
python3 scripts/generate_data.py
python3 scripts/build_wild.py

echo "== 2. train ($BASE_MODEL, $ITERS iters)"
START=$(date +%s)
mlx_lm.lora --model "$BASE_MODEL" --train --data data/mlx --adapter-path adapters \
  --iters "$ITERS" --batch-size 4 --num-layers 16 --learning-rate 1e-4 \
  --max-seq-length 2048 --mask-prompt --steps-per-report 50 --steps-per-eval 200 2>&1 | tee results/train.log
echo "train_seconds=$(( $(date +%s) - START ))" | tee -a results/train.log
du -sh adapters | tee -a results/train.log

echo "== 3. serve"
mlx_lm.server --model "$BASE_MODEL" --port 8081 > results/server-base.log 2>&1 &
BASE_PID=$!
mlx_lm.server --model "$BASE_MODEL" --adapter-path adapters --port 8080 > results/server-tuned.log 2>&1 &
TUNED_PID=$!
trap 'kill $BASE_PID $TUNED_PID 2>/dev/null || true' EXIT
for port in 8080 8081; do
  until curl -s "http://127.0.0.1:$port/v1/models" > /dev/null; do sleep 2; done
done

echo "== 4. eval"
rm -f results/summary.jsonl
for set in test wild; do
  python3 scripts/eval.py --arm local --name base  --url http://127.0.0.1:8081 --set $set
  python3 scripts/eval.py --arm local --name tuned --url http://127.0.0.1:8080 --set $set
  if [ "${SKIP_CLAUDE:-0}" != "1" ]; then
    python3 scripts/eval.py --arm claude --name claude --set $set --claude-model "${CLAUDE_MODEL:-}"
  fi
done

python3 scripts/report.py
