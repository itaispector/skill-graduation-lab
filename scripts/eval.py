#!/usr/bin/env python3
"""Score one contender on one test set.

Arms:
  local   any OpenAI-compatible server (mlx_lm.server, llama-server, Ollama /v1)
  claude  Claude Code headless (`claude -p`), same rules, counts tokens and cost

Usage:
  python3 scripts/eval.py --arm local --name tuned --url http://127.0.0.1:8080 --set test
  python3 scripts/eval.py --arm claude --name claude --set wild [--claude-model sonnet]

Writes results/<name>-<set>.jsonl (one row per component) and prints a summary.
"""
import argparse, json, re, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = (ROOT / "skill/react-team-review/SKILL.md").read_text().split("---", 2)[2].strip()
ALL_RULES = [f"R{i}" for i in range(1, 9)]


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m:
        return None
    try:
        obj = json.loads(m.group(0))
        return [f for f in obj.get("findings", []) if isinstance(f, dict) and f.get("rule") in ALL_RULES]
    except (json.JSONDecodeError, AttributeError):
        return None


def ask_local(url, numbered, model):
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 256, "messages": [
        {"role": "system", "content": RULES}, {"role": "user", "content": numbered}]}).encode()
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        out = json.loads(r.read())
    return out["choices"][0]["message"]["content"], {}


def ask_claude(numbered, model):
    prompt = f"{RULES}\n\nReview this component. Reply with the JSON only.\n\n{numbered}"
    cmd = ["claude", "-p", prompt, "--output-format", "json", "--max-turns", "1"]
    if model:
        cmd += ["--model", model]
    out = json.loads(subprocess.run(cmd, capture_output=True, text=True, timeout=600).stdout)
    u = out.get("usage", {})
    usage = {"input_tokens": u.get("input_tokens", 0), "output_tokens": u.get("output_tokens", 0),
             "cache_read": u.get("cache_read_input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0),
             "cost_usd": out.get("total_cost_usd", 0)}
    return out.get("result", ""), usage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=["local", "claude"], required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--set", choices=["test", "wild"], default="test")
    ap.add_argument("--url", default="http://127.0.0.1:8080")
    ap.add_argument("--model", default="default_model")
    ap.add_argument("--claude-model", default="")
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    rows = [json.loads(l) for l in open(ROOT / f"data/{a.set}.jsonl")]
    if a.limit:
        rows = rows[: a.limit]
    out_path = ROOT / f"results/{a.name}-{a.set}.jsonl"
    out_path.parent.mkdir(exist_ok=True)
    tp = {r: 0 for r in ALL_RULES}; fp = dict(tp); fn = dict(tp)
    exact = parse_fail = line_ok = 0
    latency, usage_total = [], {}
    with open(out_path, "w") as fh:
        for i, row in enumerate(rows):
            t0 = time.time()
            text, usage = ask_local(a.url, row["numbered"], a.model) if a.arm == "local" else ask_claude(row["numbered"], a.claude_model)
            dt = time.time() - t0
            latency.append(dt)
            for k, v in usage.items():
                usage_total[k] = usage_total.get(k, 0) + v
            pred = parse(text)
            if pred is None:
                parse_fail += 1
                pred = []
            truth = {f["rule"]: f["line"] for f in row["findings"]}
            got = {}
            for f in pred:
                got.setdefault(f["rule"], f.get("line"))
            for r in ALL_RULES:
                if r in truth and r in got:
                    tp[r] += 1
                    if isinstance(got[r], int) and abs(got[r] - truth[r]) <= 1:
                        line_ok += 1
                elif r in got:
                    fp[r] += 1
                elif r in truth:
                    fn[r] += 1
            exact += set(truth) == set(got)
            fh.write(json.dumps({"i": i, "truth": truth, "got": got, "raw": text, "sec": round(dt, 3), **usage}) + "\n")
            print(f"\r{a.name}/{a.set} {i + 1}/{len(rows)}", end="", file=sys.stderr)
    print(file=sys.stderr)

    TP, FP, FN = sum(tp.values()), sum(fp.values()), sum(fn.values())
    prec = TP / (TP + FP) if TP + FP else 0
    rec = TP / (TP + FN) if TP + FN else 0
    summary = {
        "name": a.name, "set": a.set, "n": len(rows),
        "precision": round(prec, 3), "recall": round(rec, 3),
        "f1": round(2 * prec * rec / (prec + rec), 3) if prec + rec else 0,
        "exact_match": round(exact / len(rows), 3),
        "line_within_1": round(line_ok / TP, 3) if TP else 0,
        "parse_failures": parse_fail,
        "avg_sec": round(sum(latency) / len(latency), 2),
        "per_rule_f1": {r: round(2 * tp[r] / (2 * tp[r] + fp[r] + fn[r]), 3) if tp[r] + fp[r] + fn[r] else None for r in ALL_RULES},
        **{f"total_{k}": round(v, 4) for k, v in usage_total.items()},
    }
    with open(ROOT / "results/summary.jsonl", "a") as fh:
        fh.write(json.dumps(summary) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
