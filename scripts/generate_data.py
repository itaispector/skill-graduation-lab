#!/usr/bin/env python3
"""Generate labeled React components for the react-team-review skill.

Each component is assembled from blocks. Every rule (R1-R8) is either broken
or written the correct way, so the model sees both sides. Labels are exact:
we know which line each violation sits on because we inserted it.

Train/valid use one set of domains, test uses domains the model never saw,
so a good test score can't come from memorizing names.

Usage: python3 scripts/generate_data.py [--train 1500 --valid 150 --test 150]
"""
import argparse, json, random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES_PROMPT = (ROOT / "skill/react-team-review/SKILL.md").read_text().split("---", 2)[2].strip()

TRAIN_DOMAINS = [
    ("Order", "orders", ["total", "status", "customer"]),
    ("User", "users", ["email", "role", "lastSeen"]),
    ("Ticket", "tickets", ["priority", "assignee", "title"]),
    ("Song", "songs", ["artist", "duration", "bpm"]),
    ("Invoice", "invoices", ["amount", "dueDate", "client"]),
    ("Product", "products", ["price", "stock", "sku"]),
    ("Task", "tasks", ["owner", "deadline", "label"]),
    ("Comment", "comments", ["author", "body", "likes"]),
    ("Playlist", "playlists", ["curator", "trackCount", "mood"]),
    ("Repo", "repos", ["stars", "language", "updatedAt"]),
]
TEST_DOMAINS = [
    ("Booking", "bookings", ["guest", "checkIn", "nights"]),
    ("Shipment", "shipments", ["carrier", "eta", "weight"]),
    ("Lesson", "lessons", ["teacher", "level", "room"]),
    ("Alert", "alerts", ["severity", "source", "firedAt"]),
]
HEX = ["#ff5a5f", "#1a73e8", "#222", "#f4b400", "#0f9d58", "#999999", "#e91e63", "#333333"]
TOKENS = ["primary", "muted", "danger", "accent", "text", "surface"]
TITLES = ["Recent {p}", "All {p}", "Your {p}", "Pending {p}", "Latest {p}"]
EMPTY = ["No {p} yet", "Nothing to show", "No {p} found"]
BUTTONS = ["Refresh", "Load more", "Add new", "Retry"]


def title_key(p):
    return f"{p}.title"


class Builder:
    def __init__(self):
        self.lines, self.labels = [], {}

    def add(self, text, rule=None):
        self.lines.append(text)
        if rule and rule not in self.labels:
            self.labels[rule] = len(self.lines)


def make_component(rng, domains):
    Ent, plural, fields = rng.choice(domains)
    f1, f2, f3 = fields
    name = rng.choice(["", "Recent", "Team", "Pinned", "Archived"]) + Ent + rng.choice(["List", "Panel", "Table", "Feed", "Board"])
    filt = rng.choice(["filter", "query", "teamId", "status", "page"])
    p = 0.35
    v = {r: rng.random() < p for r in ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8"]}
    if v["R1"] and v["R2"]:
        v[rng.choice(["R1", "R2"])] = False
    use_fetch = v["R5"]
    b = Builder()

    imports = ["useEffect", "useState"]
    b.add(f"import {{ {', '.join(imports)} }} from 'react';")
    if not use_fetch:
        b.add("import { useApi } from '../hooks/useApi';")
    b.add("import { useTranslation } from '../i18n';")
    b.add("import { theme } from '../theme';")
    b.add("import { analytics } from '../analytics';")
    b.add("")
    b.add(f"type {Ent} = {{ id: string; {f1}: string; {f2}: string; {f3}: number }};")
    b.add("")
    b.add(f"export function {name}({{ {filt}, onSelect }}: {{ {filt}: string; onSelect: (id: string) => void }}) {{")
    b.add("  const { t } = useTranslation();")
    b.add(f"  const [selected, setSelected] = useState<string | null>(null);")

    # data loading block (R5)
    if use_fetch:
        b.add(f"  const [{plural}, set{Ent}s] = useState<{Ent}[]>([]);")
        b.add("")
        b.add("  useEffect(() => {")
        b.add(f"    fetch(`/api/{plural}?{filt}=${{{filt}}}`)", "R5")
        b.add("      .then((res) => res.json())")
        b.add(f"      .then(set{Ent}s);")
        b.add(f"  }}, [{filt}]);")
    else:
        b.add(f"  const {{ data: loaded = [] }} = useApi<{Ent}[]>(`/api/{plural}?{filt}=${{{filt}}}`);")
        b.add(f"  const [{plural}, set{Ent}s] = useState<{Ent}[]>(loaded);")

    # side effect block (R3, R8)
    b.add("")
    kind = rng.choice(["title", "track"])
    good = f"[{filt}, selected, {plural}.length]" if kind == "title" else f"[{filt}, selected]"
    deps = "[]" if v["R3"] else good
    if v["R8"]:
        b.add("  useEffect(async () => {", "R8")
        if kind == "title":
            b.add(f"    const count = await Promise.resolve({plural}.length);")
            b.add(f"    document.title = `${{{filt}}}: ${{selected ?? count}}`;", "R3" if v["R3"] else None)
        else:
            b.add(f"    await analytics.track('{plural}_viewed', {{ {filt}, selected }});", "R3" if v["R3"] else None)
        b.add(f"  }}, {deps});")
    else:
        b.add("  useEffect(() => {")
        if kind == "title":
            b.add(f"    document.title = `${{{filt}}}: ${{selected ?? {plural}.length}}`;", "R3" if v["R3"] else None)
        else:
            b.add("    const report = async () => {")
            b.add(f"      await analytics.track('{plural}_viewed', {{ {filt}, selected }});", "R3" if v["R3"] else None)
            b.add("    };")
            b.add("    report();")
        b.add(f"  }}, {deps});")

    # handler block (R4)
    b.add("")
    b.add(f"  const add{Ent} = (item: {Ent}) => {{")
    if v["R4"]:
        how = rng.choice(["push", "unshift"])
        b.add(f"    {plural}.{how}(item);", "R4")
        b.add(f"    set{Ent}s({plural});")
    else:
        if rng.random() < 0.5:
            b.add(f"    set{Ent}s([...{plural}, item]);")
        else:
            b.add(f"    set{Ent}s((prev) => [item, ...prev]);")
    b.add("  };")

    # render block (R1, R2, R6, R7)
    b.add("")
    b.add("  return (")
    b.add(f'    <section className="{plural}-panel" data-testid="{plural}-panel">')
    title = rng.choice(TITLES).format(p=plural)
    if v["R6"]:
        b.add(f"      <h2>{title}</h2>", "R6")
    else:
        b.add(f"      <h2>{{t('{title_key(plural)}')}}</h2>")
    if v["R7"]:
        b.add(f"      <p style={{{{ color: '{rng.choice(HEX)}' }}}}>", "R7")
    else:
        b.add(f"      <p style={{{{ color: theme.colors.{rng.choice(TOKENS)} }}}}>")
    b.add(f"        {{{plural}.length === 0 ? t('{plural}.empty') : t('{plural}.count', {{ n: {plural}.length }})}}")
    b.add("      </p>")
    b.add("      <ul>")
    if v["R1"]:
        b.add(f"        {{{plural}.map(({Ent[0].lower()}) => (", None)
        b.add(f"          <li onClick={{() => onSelect({Ent[0].lower()}.id)}}>", "R1")
    elif v["R2"]:
        b.add(f"        {{{plural}.map(({Ent[0].lower()}, i) => (")
        b.add(f"          <li key={{i}} onClick={{() => onSelect({Ent[0].lower()}.id)}}>", "R2")
    else:
        idx = rng.random() < 0.3
        b.add(f"        {{{plural}.map(({Ent[0].lower()}{', i' if idx else ''}) => (")
        b.add(f"          <li key={{{Ent[0].lower()}.id}} data-pos={{{'i' if idx else 0}}} onClick={{() => onSelect({Ent[0].lower()}.id)}}>")
    b.add(f"            {{{Ent[0].lower()}.{f1}}} . {{{Ent[0].lower()}.{f2}}}")
    b.add("          </li>")
    b.add("        ))}")
    b.add("      </ul>")
    b.add(f'      <button className="btn" onClick={{() => setSelected(null)}}>{{t(\'common.reset\')}}</button>')
    b.add("    </section>")
    b.add("  );")
    b.add("}")

    code = "\n".join(b.lines)
    numbered = "\n".join(f"{i + 1}| {line}" for i, line in enumerate(b.lines))
    findings = sorted(({"rule": r, "line": ln} for r, ln in b.labels.items()), key=lambda f: (f["line"], f["rule"]))
    return code, numbered, findings


def to_example(numbered, findings):
    return {"messages": [
        {"role": "system", "content": RULES_PROMPT},
        {"role": "user", "content": numbered},
        {"role": "assistant", "content": json.dumps({"findings": findings})},
    ]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", type=int, default=1500)
    ap.add_argument("--valid", type=int, default=150)
    ap.add_argument("--test", type=int, default=150)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    out = ROOT / "data"
    out.mkdir(exist_ok=True)
    seen = set()
    for split, n, domains, seed in [("train", a.train, TRAIN_DOMAINS, a.seed),
                                    ("valid", a.valid, TRAIN_DOMAINS, a.seed + 1),
                                    ("test", a.test, TEST_DOMAINS, a.seed + 2)]:
        rng = random.Random(seed)
        rows = []
        while len(rows) < n:
            code, numbered, findings = make_component(rng, domains)
            if code in seen:
                continue
            seen.add(code)
            rows.append(to_example(numbered, findings) if split != "test" else
                        {"code": code, "numbered": numbered, "findings": findings})
        # mlx-lm reads train/valid from data/mlx; the test set keeps raw labels for eval.py
        target = out / "mlx" / f"{split}.jsonl" if split != "test" else out / "test.jsonl"
        target.parent.mkdir(exist_ok=True)
        with open(target, "w") as fh:
            for r in rows:
                fh.write(json.dumps(r) + "\n")
        print(f"{split}: {len(rows)}")


if __name__ == "__main__":
    main()
