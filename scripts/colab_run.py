"""Colab (T4) version of run_all.sh for the base and tuned arms.
PyTorch + PEFT instead of MLX. Same data (same generator and seed), same rules, same scorer logic.
Expects the lab files under /content/lab (written by the bootstrap cell)."""
import json, os, re, subprocess, sys, time, math, random
os.chdir("/content/lab")
subprocess.run([sys.executable, "scripts/generate_data.py"], check=True)
subprocess.run([sys.executable, "scripts/build_wild.py"], check=True)

import torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import LoraConfig, get_peft_model

MODEL = os.environ.get("BASE_MODEL", "Qwen/Qwen2.5-Coder-1.5B-Instruct")
RULES = open("skill/react-team-review/SKILL.md").read().split("---", 2)[2].strip()
ALL = [f"R{i}" for i in range(1, 9)]
LOG = open("/content/progress.log", "a")
def log(*a):
    s = " ".join(str(x) for x in a); print(s, flush=True); LOG.write(s + "\n"); LOG.flush()

log("gpu", torch.cuda.get_device_name(0))
tok = AutoTokenizer.from_pretrained(MODEL)
tok.padding_side = "left"
model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float16).cuda()

def prompt_ids(numbered):
    msgs = [{"role": "system", "content": RULES}, {"role": "user", "content": numbered}]
    return tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=False)

def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    if not m: return None
    try:
        return [f for f in json.loads(m.group(0)).get("findings", []) if isinstance(f, dict) and f.get("rule") in ALL]
    except Exception:
        return None

@torch.no_grad()
def generate(texts, bs=16):
    outs = []
    for i in range(0, len(texts), bs):
        enc = tok(texts[i:i + bs], return_tensors="pt", padding=True).to("cuda")
        with torch.autocast("cuda", dtype=torch.float16):
            g = model.generate(**enc, max_new_tokens=160, do_sample=False, pad_token_id=tok.eos_token_id)
        outs += tok.batch_decode(g[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return outs

def score(name, split, rows, outs, sec_per_review):
    tp = {r: 0 for r in ALL}; fp = dict(tp); fn = dict(tp); exact = fails = line_ok = 0
    preds = []
    for row, text in zip(rows, outs):
        p = parse(text)
        if p is None: fails += 1; p = []
        truth = {f["rule"]: f["line"] for f in row["findings"]}
        got = {}
        for f in p: got.setdefault(f["rule"], f.get("line"))
        preds.append(got)
        for r in ALL:
            if r in truth and r in got:
                tp[r] += 1; line_ok += isinstance(got[r], int) and abs(got[r] - truth[r]) <= 1
            elif r in got: fp[r] += 1
            elif r in truth: fn[r] += 1
        exact += set(truth) == set(got)
    TP, FP, FN = sum(tp.values()), sum(fp.values()), sum(fn.values())
    P = TP / (TP + FP) if TP + FP else 0; R = TP / (TP + FN) if TP + FN else 0
    s = {"name": name, "set": split, "n": len(rows), "f1": round(2 * P * R / (P + R), 3) if P + R else 0,
         "precision": round(P, 3), "recall": round(R, 3), "exact_match": round(exact / len(rows), 3),
         "line_within_1": round(line_ok / TP, 3) if TP else 0, "parse_failures": fails,
         "sec_per_review_single": sec_per_review,
         "per_rule_f1": {r: round(2 * tp[r] / (2 * tp[r] + fp[r] + fn[r]), 3) if tp[r] + fp[r] + fn[r] else None for r in ALL}}
    return s, preds

def evaluate(name):
    res = []
    for split in ["test", "wild"]:
        rows = [json.loads(l) for l in open(f"data/{split}.jsonl")]
        texts = [prompt_ids(r["numbered"]) for r in rows]
        model.eval()
        t0 = time.time(); [generate([t], 1) for t in texts[:10]]; single = round((time.time() - t0) / 10, 2)
        outs = generate(texts)
        s, preds = score(name, split, rows, outs, single)
        log("RESULT", json.dumps(s))
        json.dump({"summary": s, "raw": outs, "preds": preds}, open(f"/content/out_{name}_{split}.json", "w"))
        res.append(s)
    return res

# ---- train ----
cfg = LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                 target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
model = get_peft_model(model, cfg)
for n, p in model.named_parameters():
    if p.requires_grad: p.data = p.data.float()
model.print_trainable_parameters()

with model.disable_adapter():
    base_results = evaluate("base")

train = [json.loads(l)["messages"] for l in open("data/mlx/train.jsonl")]
def encode(msgs):
    prompt = tok.apply_chat_template(msgs[:2], add_generation_prompt=True, tokenize=False)
    full = prompt + msgs[2]["content"] + tok.eos_token
    p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    ids = tok(full, add_special_tokens=False)["input_ids"]
    return ids, [-100] * len(p_ids) + ids[len(p_ids):]
data = [encode(m) for m in train]
log("examples", len(data), "max_len", max(len(d[0]) for d in data))

model.train(); model.gradient_checkpointing_enable(); model.enable_input_require_grads()
opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4)
scaler = torch.cuda.amp.GradScaler()
BS, EPOCHS = 4, 1
steps = math.ceil(len(data) / BS) * EPOCHS
random.seed(0); order = list(range(len(data)))
t0 = time.time(); step = 0
for ep in range(EPOCHS):
    random.shuffle(order)
    for i in range(0, len(order), BS):
        batch = [data[j] for j in order[i:i + BS]]
        L = max(len(b[0]) for b in batch)
        ids = torch.tensor([b[0] + [tok.pad_token_id] * (L - len(b[0])) for b in batch]).cuda()
        lab = torch.tensor([b[1] + [-100] * (L - len(b[1])) for b in batch]).cuda()
        att = torch.tensor([[1] * len(b[0]) + [0] * (L - len(b[0])) for b in batch]).cuda()
        lr = 1e-4 * min(1, (step + 1) / 20) * max(0.1, 1 - step / steps)
        for g in opt.param_groups: g["lr"] = lr
        with torch.autocast("cuda", dtype=torch.float16):
            loss = model(input_ids=ids, attention_mask=att, labels=lab).loss
        scaler.scale(loss).backward(); scaler.step(opt); scaler.update(); opt.zero_grad()
        step += 1
        if step % 25 == 0 or step == 1:
            log(f"step {step}/{steps} loss {loss.item():.4f} elapsed {time.time() - t0:.0f}s")
train_sec = round(time.time() - t0)
model.gradient_checkpointing_disable()
model.save_pretrained("/content/adapter")
size = sum(os.path.getsize(os.path.join("/content/adapter", f)) for f in os.listdir("/content/adapter"))
log("TRAIN", json.dumps({"train_seconds": train_sec, "steps": steps, "adapter_mb": round(size / 1e6, 1)}))

tuned_results = evaluate("tuned")
log("DONE")
