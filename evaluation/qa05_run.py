"""Run one QA-05 model on CUDA using a prepared manifest."""
import argparse
import csv
import json
import math
import time
from collections import Counter
from pathlib import Path

from qa05_prepare import build, card_v2
from run import digest, load_cases, prompt_ids, summarize, target_ids

HELDOUT_COVERAGE = {"npc_v2": 169, "light": 169}


def load_batch(manifest_path, heldout_path, dev_path, data09_manifest_path=None):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected, dev = build()
    if any(manifest.get(key) != value for key, value in expected.items()
           if key not in {"heldout", "version", "status"}):
        raise ValueError("Manifest does not match the prepared QA-05 cases or settings")
    if dev_path is not None:
        rows = load_cases(dev_path, manifest["dev_sha256"], len(dev))
        if rows != dev:
            raise ValueError("Development cases do not match the source cards")
        return manifest, [(row, 42) for row in rows]
    locked = manifest["heldout"]
    if not locked or manifest.get("status") != "locked":
        raise ValueError("Batch requires a locked DATA-09 manifest")
    if manifest["version"] == expected["version"] and any(
            locked.get(key) != value for key, value in expected["heldout"].items()):
        raise ValueError("Held-out metadata differs from the QA-05 lock")
    if data09_manifest_path is None or digest(data09_manifest_path) != locked.get("data09_manifest_sha256"):
        raise ValueError("Missing or mismatched DATA-09 manifest checksum")
    data09 = json.loads(data09_manifest_path.read_text(encoding="utf-8"))["heldout"]
    count = sum(HELDOUT_COVERAGE.values())
    for entry in (locked, data09):
        if entry["count"] != count or entry["by_source"] != HELDOUT_COVERAGE:
            raise ValueError("Held-out must contain 169 NPC and 169 LIGHT rows")
    if locked["sha256"] != data09["sha256"]:
        raise ValueError("Held-out checksum differs between QA-05 and DATA-09")
    rows = load_cases(heldout_path, data09["sha256"], count)
    coverage = Counter(row["source"] for row in rows)
    if coverage != HELDOUT_COVERAGE:
        raise ValueError("Held-out source coverage mismatch")
    ids = [row["test_id"] for row in manifest["cases"] + rows]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate test ID")
    ids_by_source = data09["ids_by_source"]
    if not isinstance(ids_by_source, dict) or set(ids_by_source) != set(HELDOUT_COVERAGE):
        raise ValueError("Invalid DATA-09 held-out ID lists")
    for source, expected_count in HELDOUT_COVERAGE.items():
        expected_ids = ids_by_source[source]
        if (not isinstance(expected_ids, list) or len(expected_ids) != expected_count
                or any(not isinstance(value, str) or not value.strip() for value in expected_ids)):
            raise ValueError(f"Invalid DATA-09 held-out ID list: {source}")
        actual_ids = {row["test_id"] for row in rows if row["source"] == source}
        if actual_ids != set(expected_ids):
            raise ValueError(f"Held-out IDs differ from DATA-09: {source}")
    for row in rows:
        parsed = card_v2.parse_card(row["messages"][0]["content"])
        if row["messages"][0]["role"] != "system" or not parsed or parsed[0] != 1:
            raise ValueError(f"Expected a variant-1 held-out card: {row['test_id']}")
        if not isinstance(row["reference"], str) or not row["reference"].strip():
            raise ValueError(f"Missing held-out reference: {row['test_id']}")
    return manifest, ([(row, seed) for row in manifest["cases"] for seed in manifest["custom_seeds"]]
                      + [(row, seed) for row in rows for seed in manifest["heldout_seeds"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, type=Path)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--heldout", type=Path)
    inputs.add_argument("--dev", type=Path)
    parser.add_argument("--data09-manifest", type=Path)
    parser.add_argument("--experiment", required=True, choices=("E0", "E1", "E3-v2", "E4"))
    parser.add_argument("--adapter", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if (args.experiment != "E0") != bool(args.adapter):
        parser.error("E1, E3-v2 and E4 require an adapter; E0 takes none")
    if bool(args.heldout) != bool(args.data09_manifest):
        parser.error("--heldout and --data09-manifest must be supplied together")
    manifest, jobs = load_batch(args.manifest, args.heldout, args.dev, args.data09_manifest)
    if args.heldout and (manifest["version"] != "qa-05-v1" or not manifest.get("judge")
                         or not manifest.get("criteria") or not manifest.get("locked_at_utc")):
        parser.error("Final batch requires QA-05 lock with judge and criteria")

    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    if not torch.cuda.is_available():
        raise RuntimeError("CUDA required")
    dtype = torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
    quantization = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                     bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=dtype)
    tokenizer = AutoTokenizer.from_pretrained(manifest["base"], revision=manifest["revision"])
    model = AutoModelForCausalLM.from_pretrained(
        manifest["base"], revision=manifest["revision"], device_map={"": 0},
        quantization_config=quantization, torch_dtype=dtype)
    adapter = {}
    if args.adapter:
        from peft import PeftModel
        adapter = {path.name: digest(path) for path in sorted(args.adapter.iterdir())
                   if path.is_file() and path.suffix in {".json", ".safetensors", ".bin"}}
        model = PeftModel.from_pretrained(model, str(args.adapter))
    model.eval()

    args.output.mkdir(parents=True, exist_ok=False)
    meta = dict(run_id=args.output.name, experiment_id=args.experiment, adapter=adapter,
                manifest_sha256=digest(args.manifest), base=manifest["base"], revision=manifest["revision"],
                decoding=manifest["decoding"], dtype=str(dtype), torch=torch.__version__,
                transformers=transformers.__version__, expected_rows=len(jobs), complete=False)
    meta_path = args.output / "run.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    losses = {source: [0.0, 0, 0] for source in ("npc_v2", "light")}
    failures = 0
    decoding = manifest["decoding"]
    with torch.inference_mode(), (args.output / "predictions.jsonl").open("x", encoding="utf-8") as out:
        for row, seed in jobs:
            record = dict(run_id=meta["run_id"], experiment_id=args.experiment, test_id=row["test_id"],
                          seed=seed, source=row.get("source", "custom"), response="", input_tokens=0,
                          output_tokens=0, truncated=False, status="ok", error_code=None)
            start = time.perf_counter()
            try:
                prefix = prompt_ids(tokenizer, row)
                record["input_tokens"] = len(prefix)
                if len(prefix) + decoding["max_new_tokens"] > 4096:
                    raise ValueError("Generation context limit")
                ids = torch.tensor([prefix], device=model.device)
                transformers.set_seed(seed)
                sequence = model.generate(ids, attention_mask=torch.ones_like(ids), **decoding)
                tokens = sequence[0, len(prefix):].tolist()
                record.update(response=tokenizer.decode(tokens, skip_special_tokens=True),
                              output_tokens=len(tokens), truncated=bool(
                                  len(tokens) == decoding["max_new_tokens"]
                                  and tokens[-1] != tokenizer.eos_token_id))
            except (RuntimeError, ValueError) as exc:
                record.update(status="error", error_code=type(exc).__name__)
                failures += 1
            record["latency_ms"] = round((time.perf_counter() - start) * 1000)
            if "reference" in row:
                sums = losses[row["source"]]
                try:
                    prefix = prompt_ids(tokenizer, row)
                    target = target_ids(tokenizer, row, prefix)
                    if len(prefix) + len(target) > 2048:
                        raise ValueError("Held-out loss context limit")
                    ids = torch.tensor([prefix + target], device=model.device)
                    labels = ids.clone()
                    labels[:, :len(prefix)] = -100
                    loss = model(ids, labels=labels, use_cache=False).loss.item()
                    if not math.isfinite(loss):
                        raise ValueError("Nonfinite loss")
                    sums[0] += loss * len(target)
                    sums[1] += len(target)
                except (RuntimeError, ValueError) as exc:
                    record["loss_error"] = type(exc).__name__
                    sums[2] += 1
            out.write(json.dumps(record, ensure_ascii=False) + "\n")

    if args.heldout:
        losses["all"] = [sum(values) for values in zip(*losses.values())]
        with (args.output / "test_loss_results.csv").open("x", newline="", encoding="utf-8") as out:
            writer = csv.DictWriter(out, ["source", "nll_sum", "target_tokens", "mean_nll",
                                         "perplexity", "failed_samples"])
            writer.writeheader()
            for source, (nll, tokens, failed) in losses.items():
                writer.writerow(dict(source=source, failed_samples=failed, **summarize(nll, tokens)))
    loss_failures = sum(values[2] for source, values in losses.items() if source != "all")
    meta.update(complete=True, generation_failures=failures, loss_failures=loss_failures)
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return int(bool(failures or loss_failures))


if __name__ == "__main__":
    raise SystemExit(main())
