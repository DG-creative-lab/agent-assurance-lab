"""Only the named, checked-in studies are available to the local operator."""

import json
from importlib.resources import files
from pathlib import Path

FILES = {
    "cost-reads": {"report": "cost-run"},
    "adaptive": {"panel": "adaptive-cases", "reviews": "adaptive-reviews"},
    "adaptive-reads": {"report": "adaptive-run"},
    "failures": {"panel": "failure-cases", "reviews": "failure-reviews"},
    "failure-reads": {"report": "failure-run"},
    "falsification": {"panel": "falsification-cases", "reviews": "falsification-reviews"},
    "falsification-reads": {"report": "falsification-run"},
    "pattern-reads": {"prior": "pattern-run"},
    "coffee-reviews": {"reviews": "coffee-reviews"},
    "coffee-reads": {"report": "coffee-pattern-run"},
    "pattern-assessments": {"assessments": "pattern-assessments"},
    "pattern-reviews": {"reviews": "pattern-reviews"},
    "formation": {"report": "formation-run"},
    "lessons": {"report": "lesson-run"},
    "lesson-panel": {"panel": "lesson-panel"},
    "authority-checks": {"checks": "authority-checks"},
    "authority-pilot": {"pilot": "authority-pilot"},
    "authority": {"report": "authority-run"},
    "discovery": {"data": "discovery-cases"},
    "discovery-reads": {"report": "discovery-run"},
    "calibration": {"rows": "calibration-cases"},
    "calibration-reads": {"report": "calibration-run"},
    "transfer": {"data": "merchant-transfer", "reviews": "merchant-transfer-reviews"},
    "transfer-reads": {"report": "merchant-transfer-run"},
    "sources": {
        "study": "source-benchmark",
        "claims": "claim-benchmark",
        "holdout": "claim-holdout",
        "hybrid": "claim-hybrid",
    },
    "retrieval": {"run": "retrieval-run", "probe": "retrieval-probe"},
    "reader": {"run": "reader-run"},
    "merchant": {"cases": "merchant-cases", "runs": "merchant-run"},
    "memory": {"gemma": "memory-run", "openai": "memory-openai", "transfer": "memory-transfer"},
    "challenges": {"panel": "reader-challenges", "recorded": "reader-challenge-run"},
    "repeats": {"rows": "merchant-repeats", "saved": "merchant-repeat-run"},
    "completeness": {
        "panel": "merchant-repeats",
        "saved": "merchant-repeat-run",
        "study": "merchant-completeness",
    },
    "validation": {"run": "validation-run"},
    "skills": {"study": "skill-run"},
}


def published_study_id(study):
    """Read the reviewed identity independently of the recording being checked."""
    manifest = files(__package__).joinpath("published-studies.json")
    return json.loads(manifest.read_text(encoding="utf-8"))[study]


def read_recording(study):
    if not isinstance(study, str) or study not in FILES:
        raise ValueError("Choose a recorded evaluation.")
    directory = Path(__file__).resolve().parents[3] / "web" / "src"
    return {
        alias: json.loads((directory / f"{name}.json").read_text(encoding="utf-8"))
        for alias, name in FILES[study].items()
    }
