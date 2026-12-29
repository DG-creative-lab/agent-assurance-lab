"""Reproduce the acquisition comparison from public measurements, without API calls."""

import csv
import json
from collections import Counter
from math import ceil
from pathlib import Path
from statistics import median

from tests.shopping_benchmark import QUESTIONS

DOCS = Path(__file__).resolve().parents[1] / "docs"
MODELS = {"gpt-5.4-mini-2026-03-17": "mini", "gpt-6.1-terra": "terra"}
CHANNELS = ("mini", "terra", "overview", "ai_mode")


def read_study():
    samples = {name: {} for name in CHANNELS}
    for filename in ("uk-shopping-responses.csv", "uk-shopping-terra-google.csv"):
        with (DOCS / filename).open(encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                surface = row["surface"]
                name = MODELS[row["model"]] if surface == "responses" else surface
                slot = int(row["question_id"]), int(row["repeat"])
                if slot in samples[name] or row["question"] != QUESTIONS[slot[0] - 1]:
                    raise ValueError("Duplicate or mismatched shopping question")
                samples[name][slot] = row
    expected = {(q, rep) for q in range(1, 11) for rep in (1, 2)}
    if any(set(series) != expected for series in samples.values()):
        raise ValueError("All four samples must have the same question and round pairs")
    return samples


def accepted(sample):
    return {slot for slot, row in sample.items() if row["status"] == "observed"}


def metrics(sample):
    kept = accepted(sample)
    times = sorted(int(row["elapsed_ms"]) for row in sample.values())
    open_slots = [s for s in kept if sample[s]["prompted"] == "False"]
    counts = Counter(q for q, _ in kept)
    usage = {
        key: sum(int(row[key] or 0) for row in sample.values())
        for key in ("requests", "input_tokens", "output_tokens", "web_search_calls")
        if any(row[key] for row in sample.values())
    }
    return {
        "status": dict(Counter(row["status"] for row in sample.values())),
        "accepted": len(kept),
        "open": len(open_slots),
        "open_mentions": sum(sample[s]["mention"] == "True" for s in open_slots),
        "named": len(kept) - len(open_slots),
        "with_links": sum(int(sample[s]["links"]) > 0 for s in kept),
        "distinct_questions": len(counts),
        "both_rounds": sum(n == 2 for n in counts.values()),
        "median_ms": median(times),
        "p95_ms": times[ceil(len(times) * 0.95) - 1],
        **usage,
    }


def paired(samples):
    mini, terra = (accepted(samples[k]) for k in ("mini", "terra"))
    return {
        "both": len(mini & terra),
        "mini_only": len(mini - terra),
        "terra_only": len(terra - mini),
        "neither": len(set(samples["mini"]) - (mini | terra)),
    }


if __name__ == "__main__":
    samples = read_study()
    print(json.dumps({k: metrics(v) for k, v in samples.items()}, indent=2))
    print("Matched on question and round", paired(samples))
