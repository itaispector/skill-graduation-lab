#!/usr/bin/env python3
"""Review one TSX file from stdin with the local specialist. Prints findings, or OK.
If the specialist's answer can't be parsed and REVIEW_ESCALATE=1, ask Claude instead."""
import argparse, json, os, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval import RULES, ask_local, parse  # noqa: E402

NAMES = {"R1": "missing key", "R2": "index as key", "R3": "effect missing dependency", "R4": "state mutation",
         "R5": "raw fetch, use useApi", "R6": "hardcoded text, use t()", "R7": "hex color, use theme token",
         "R8": "async function in useEffect"}

ap = argparse.ArgumentParser()
ap.add_argument("--url", default="http://127.0.0.1:8080")
a = ap.parse_args()
code = sys.stdin.read()
numbered = "\n".join(f"{i + 1}| {l}" for i, l in enumerate(code.rstrip("\n").split("\n")))
text, _ = ask_local(a.url, numbered, "default_model")
found, who = parse(text), "local"
if found is None and os.environ.get("REVIEW_ESCALATE") == "1":
    res = subprocess.run(["claude", "-p", f"{RULES}\n\nReply with the JSON only.\n\n{numbered}",
                          "--output-format", "json", "--max-turns", "1"], capture_output=True, text=True)
    found, who = parse(json.loads(res.stdout).get("result", "")), "claude"
if not found:
    print("OK" if found == [] else "react-team-review: could not read the model's answer")
else:
    for f in found:
        print(f"  line {f.get('line')}: {f['rule']} {NAMES[f['rule']]}  [{who}]")
