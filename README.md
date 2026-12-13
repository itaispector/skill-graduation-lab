# Skill Graduation Lab

Can a Claude Code skill "graduate" into a small local model you own?

The skill: **react-team-review**, 8 review rules for React/TSX components. 4 are classic React bugs, 4 are team conventions a linter can't easily express (raw `fetch` instead of `useApi`, hardcoded text instead of `t()`, hex colors instead of theme tokens). Output is JSON, so every answer is scored exactly.

Three contenders, same rules, same inputs:

| contender | what it is |
|---|---|
| `claude` | the skill as written today: Claude Code headless (`claude -p`) with the rules |
| `base` | a 1.5B open model (Qwen2.5-Coder-1.5B-Instruct, 4-bit) with the same rules, no training |
| `tuned` | the same 1.5B model after a LoRA fine-tune on 1,500 labeled examples |

Two test sets:

- **test** (150): generated like the training data, but with entity/domain names the model never saw in training.
- **wild** (24): hand-written components that do not follow the generator's template (hooks, forms, sockets, tables). This is the honest one: it shows how far a graduated skill stretches beyond what it was trained on.

## Run it (Apple Silicon Mac)

```bash
./run_all.sh                 # everything: data, training, serving, eval, report
SKIP_CLAUDE=1 ./run_all.sh   # skip the Claude arm (it uses your subscription)
BASE_MODEL=mlx-community/<other-model> ./run_all.sh
```

Results land in `results/summary.md` (F1, precision, recall, exact match, line accuracy, seconds per review, Claude tokens and cost) and per-component rows in `results/*.jsonl`. Training time and adapter size are in `results/train.log`.

## Run it on a free Colab GPU (what the article's numbers used)

Zip `skill/react-team-review/SKILL.md`, `scripts/generate_data.py`, `scripts/build_wild.py`, `data/wild_test_src.tsx` and `scripts/colab_run.py`, upload the zip to a T4 Colab runtime as `lab_bundle.zip`, then run:

```python
import os, zipfile; os.makedirs('/content/lab', exist_ok=True); zipfile.ZipFile('/content/lab_bundle.zip').extractall('/content/lab'); exec(open('/content/lab/scripts/colab_run.py').read())
```

Results from Dec 13, 2026 are in `results/colab_summary.jsonl` (small models) and `results/claude-sonnet-subagents.json` (Claude).

## Use the graduated skill

```bash
mlx_lm.server --model mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit --adapter-path adapters --port 8080
cp scripts/pre-commit /path/to/repo/.git/hooks/pre-commit && chmod +x /path/to/repo/.git/hooks/pre-commit
```

The hook reviews staged `.tsx` files with the local model. Claude is never called unless you set `REVIEW_ESCALATE=1`, and then only for answers the small model couldn't produce.

## Files

- `skill/react-team-review/SKILL.md` - the skill (the prototype). Its rules are also the system prompt for every contender.
- `scripts/generate_data.py` - labeled training/valid/test components
- `data/wild_test_src.tsx` + `scripts/build_wild.py` - the hand-written wild set
- `scripts/eval.py` - scorer for local servers and `claude -p`
- `scripts/pre-commit`, `scripts/review_file.py` - the graduated skill in daily use

## Honest limits

- Training data is synthetic. In a real graduation you'd log your skill's own runs and keep the ones you agreed with.
- The `test` set shares the generator's structure, so expect the tuned model to look great there. The `wild` set is where it can fail.
- 24 wild components is a small sample. Treat it as a signal, not a rate.
