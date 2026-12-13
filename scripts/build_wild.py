#!/usr/bin/env python3
"""Turn data/wild_test_src.tsx (hand-written, marker-labeled) into data/wild.jsonl."""
import json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
src = (ROOT / "data/wild_test_src.tsx").read_text()
chunks = re.split(r"^// ---$", src, flags=re.M)
chunks[0] = chunks[0].split("\n\n", 1)[1]  # drop the header comment
MARK = re.compile(r"\s*/\*!(R\d)\*/\s*$")
rows = []
for chunk in chunks:
    lines, findings = [], {}
    for raw in chunk.strip("\n").split("\n"):
        m = MARK.search(raw)
        line = MARK.sub("", raw) if m else raw
        lines.append(line)
        if m and m.group(1) not in findings:
            findings[m.group(1)] = len(lines)
    code = "\n".join(lines)
    rows.append({
        "code": code,
        "numbered": "\n".join(f"{i + 1}| {l}" for i, l in enumerate(lines)),
        "findings": sorted(({"rule": r, "line": n} for r, n in findings.items()), key=lambda f: f["line"]),
    })
with open(ROOT / "data/wild.jsonl", "w") as fh:
    for r in rows:
        fh.write(json.dumps(r) + "\n")
print(f"wild: {len(rows)} components, {sum(len(r['findings']) for r in rows)} violations, "
      f"{sum(1 for r in rows if not r['findings'])} clean")
