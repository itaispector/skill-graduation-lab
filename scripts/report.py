#!/usr/bin/env python3
"""Print results/summary.jsonl as a markdown table and save results/summary.md."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = [json.loads(l) for l in open(ROOT / "results/summary.jsonl")]
head = "| contender | set | n | F1 | precision | recall | exact match | line +-1 | parse fails | sec/review | Claude tokens (in+out+cache) | cost USD |"
lines = [head, "|" + "---|" * 12]
for r in rows:
    toks = sum(r.get(k, 0) for k in ["total_input_tokens", "total_output_tokens", "total_cache_read", "total_cache_write"])
    lines.append(f"| {r['name']} | {r['set']} | {r['n']} | {r['f1']} | {r['precision']} | {r['recall']} | "
                 f"{r['exact_match']} | {r['line_within_1']} | {r['parse_failures']} | {r['avg_sec']} | "
                 f"{toks or '-'} | {r.get('total_cost_usd', '-')} |")
lines += ["", "Per-rule F1:", ""]
for r in rows:
    lines.append(f"- {r['name']}/{r['set']}: " + ", ".join(f"{k}={v}" for k, v in r["per_rule_f1"].items()))
out = "\n".join(lines)
(ROOT / "results/summary.md").write_text(out + "\n")
print(out)
