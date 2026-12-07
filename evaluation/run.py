"""Batch QA-02. Run once per model on Darel's GPU."""
import argparse
import csv
import hashlib
import json
import math
import time
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = "Qwen/Qwen3-4B-Instruct-2507"
REV = "cdbee75f17c01a7cc42f958dc650907174af0554"
SEED = 42
DECODE = dict(do_sample=True, temperature=0.7, top_p=0.9, top_k=20, max_new_tokens=256)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_cases(path, sha, count):
    if digest(path) != sha:
        raise ValueError(f"Checksum mismatch: {path.name}")
    rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
    if len(rows) != count:
        raise ValueError(f"Count mismatch: {path.name}")
    return rows


def prompt_ids(tokenizer, row):
    return tokenizer.apply_chat_template(row["messages"], tokenize=True,
                                         add_generation_prompt=True, return_dict=False)


def target_ids(tokenizer, row, prompt):
    dialog = row["messages"] + [dict(role="assistant", content=row["reference"])]
    full = tokenizer.apply_chat_template(dialog, tokenize=True, return_dict=False)
    if full[:len(prompt)] != prompt:
        raise ValueError("Reference boundary mismatch")
    tail = full[len(prompt):]
    stop = tail.index(tokenizer.eos_token_id)
    if stop == 0:
        raise ValueError("Empty reference")
    return tail[:stop + 1]


def check_smoke_tokens(tokenizer, row):
    prompt = prompt_ids(tokenizer, row)
    rendered = tokenizer.decode(prompt, skip_special_tokens=False)
    if not rendered.endswith("<|im_start|>assistant\n") or row["reference"] in rendered:
        raise ValueError(f"Invalid Qwen generation prompt: {row['test_id']}")
    target = target_ids(tokenizer, row, prompt)
    if tokenizer.decode(target[:-1], skip_special_tokens=False) != row["reference"]:
        raise ValueError(f"Incorrect reference tokens: {row['test_id']}")


def summarize(nll_sum, tokens):
    mean = nll_sum / tokens if tokens else None
    return dict(nll_sum=nll_sum, target_tokens=tokens, mean_nll=mean,
                perplexity=math.exp(mean) if mean is not None else None)


def main():
    parser = argparse.ArgumentParser(__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--heldout", type=Path)
    inputs.add_argument("--smoke", action="store_true", help="Run two synthetic GPU fixtures")
    parser.add_argument("--experiment", choices=["E0", "E3"], required=True)
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if (args.experiment == "E3") != bool(args.adapter):
        parser.error("E3 requires an adapter; E0 takes none")
    lock = json.loads((HERE / "manifest.json").read_text())
    for name, sha in lock["files"].items():
        if digest(HERE / name) != sha:
            raise ValueError(f"Package mismatch: {name}")
    if args.smoke:
        rows = load_cases(HERE / "smoke.jsonl", lock["files"]["smoke.jsonl"], 2)
    else:
        rows = load_cases(HERE / "cases.jsonl", lock["files"]["cases.jsonl"], 200)
        test = load_cases(args.heldout, lock["heldout_sha256"], 338)
        if Counter(x["source"] for x in test) != {"light": 169, "npc_v2": 169}:
            raise ValueError("Unexpected source coverage")
        rows.extend(test)
    if len({r["test_id"] for r in rows}) != len(rows):
        raise ValueError("Duplicate ID")

    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required")
    tokenizer = AutoTokenizer.from_pretrained(BASE, revision=REV)
    if args.smoke:
        for row in rows:
            check_smoke_tokens(tokenizer, row)
    decoding = dict(DECODE)
    if args.smoke:
        decoding["max_new_tokens"] = 32
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                               bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype)
    model = AutoModelForCausalLM.from_pretrained(BASE, revision=REV, device_map={"": 0},
                                                 quantization_config=quant, torch_dtype=dtype)
    adapter_hashes = {}
    if args.adapter:
        from peft import PeftModel
        for path in sorted(args.adapter.iterdir()):
            if path.is_file() and path.suffix in {".json", ".safetensors", ".bin"}:
                adapter_hashes[path.name] = digest(path)
        model = PeftModel.from_pretrained(model, str(args.adapter))
    model.eval()
    args.output.mkdir(parents=True, exist_ok=False)
    run_id = args.output.name
    metadata = dict(run_id=run_id, experiment_id=args.experiment, seed=SEED, base=BASE,
                    revision=REV, adapter=adapter_hashes, dtype=str(dtype), decoding=decoding,
                    mode="smoke" if args.smoke else "batch",
                    template_sha256=hashlib.sha256(tokenizer.chat_template.encode()).hexdigest(),
                    torch=torch.__version__, transformers=transformers.__version__,
                    manifest=digest(HERE / "manifest.json"), complete=False)
    meta = args.output / "run.json"
    meta.write_text(json.dumps(metadata, indent=2))
    totals = {source: [0.0, 0, 0] for source in ("light", "npc_v2")}
    failures = 0
    with torch.inference_mode(), (args.output / "predictions.jsonl").open("x", encoding="utf8") as out:
        for row in rows:
            record = dict(run_id=run_id, test_id=row["test_id"], experiment_id=args.experiment,
                          seed=SEED, response="", input_tokens=0, output_tokens=0,
                          status="ok", error_code=None)
            start = time.perf_counter()
            try:
                prompt = prompt_ids(tokenizer, row)
                record["input_tokens"] = len(prompt)
                if len(prompt) + decoding["max_new_tokens"] > 4096:
                    raise ValueError("Context limit")
                ids = torch.tensor([prompt], device=model.device)
                transformers.set_seed(SEED)
                output = model.generate(ids, attention_mask=torch.ones_like(ids), **decoding)
                generated = output[0, len(prompt):].tolist()
                record.update(response=tokenizer.decode(generated, skip_special_tokens=True),
                              output_tokens=len(generated))
                if args.smoke and not record["response"].strip():
                    raise ValueError("Empty smoke generation")
            except (RuntimeError, ValueError) as exc:
                record.update(status="error", error_code=type(exc).__name__)
                failures += 1
            record["latency_ms"] = round((time.perf_counter() - start) * 1000)
            if "reference" in row:
                sums = totals[row["source"]]
                try:
                    prefix = prompt_ids(tokenizer, row)
                    target = target_ids(tokenizer, row, prefix)
                    if len(prefix) + len(target) > 4096:
                        raise ValueError("Loss context limit")
                    seq = torch.tensor([prefix + target], device=model.device)
                    labels = seq.clone()
                    labels[:, :len(prefix)] = -100
                    loss = model(seq, labels=labels, use_cache=False).loss.item()
                    if not math.isfinite(loss):
                        raise ValueError("Nonfinite loss")
                    sums[0] += loss * len(target)
                    sums[1] += len(target)
                except (RuntimeError, ValueError) as exc:
                    record["loss_error"] = type(exc).__name__
                    sums[2] += 1
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
    totals["all"] = [sum(values) for values in zip(*totals.values())]
    with (args.output / "test_loss_results.csv").open("x", newline="") as out:
        writer = None
        for source, (nll, tokens, failed) in totals.items():
            row = dict(run_id=run_id, experiment_id=args.experiment, split="smoke" if args.smoke else "test",
                       source=source, **summarize(nll, tokens), failed_samples=failed)
            if writer is None:
                writer = csv.DictWriter(out, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
    metadata.update(complete=True, generation_failures=failures, loss_failures=totals["all"][2])
    meta.write_text(json.dumps(metadata, indent=2))
    return int(bool(failures or totals["all"][2]))


if __name__ == "__main__":
    raise SystemExit(main())
