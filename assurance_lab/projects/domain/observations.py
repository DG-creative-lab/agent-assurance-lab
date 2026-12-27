"""Project-local collection history. A missing response never becomes an answer."""

import hashlib
import json
import re
from datetime import date

from . import find, key, now, text

MISSING = ("unavailable", "denied", "timed_out", "failed")
SAMPLING = ("frame", "inclusion_rule", "prompt_family", "limitations", "locale", "session")
FIELDS = {
    "id",
    "origin",
    "permission",
    "status",
    "assignment",
    "repetition",
    "reason",
    "retry_of",
    "correction_of",
    "merchant_permission",
    *SAMPLING,
}


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,96}", value):
        raise ValueError("Use letters, digits, dashes or underscores for collection IDs.")
    return value


def missing(fields):
    if set(fields) != {"kind", "capture"} or fields["kind"] != "manual":
        raise ValueError("Log an unsuccessful attempt without an answer or comparison.")
    capture = fields["capture"]
    if not isinstance(capture, dict) or set(capture) != {
        "surface",
        "question",
        "market",
        "captured",
    }:
        raise ValueError("Supply surface, question, market and attempt date.")
    for field, value in capture.items():
        text(value, 50000 if field == "question" else 200)
    day = date.fromisoformat(capture["captured"])
    if day.isoformat() != capture["captured"] or day > date.today():
        raise ValueError("Use an attempt date through today in YYYY-MM-DD.")
    return capture


def superseded(state, artefact):
    events = state.get("observations", [])
    corrections = {row["correction_of"] for row in events}
    return any(row["artefact"] == artefact and row["id"] in corrections for row in events)


def check_retry(linked, capture, meta):
    if linked["status"] == "observed" or capture["captured"] < linked["captured"]:
        raise ValueError("Retry a missing result on or after the original attempt.")
    if any(capture[k] != linked[k] for k in ("surface", "market", "question")):
        raise ValueError("Keep the same surface, market and question for a retry.")
    if any(meta.get(k, linked[k]) != linked[k] for k in ("origin", "repetition", *SAMPLING)):
        raise ValueError("Keep the original origin and sampling conditions for a retry.")


def merchant_reference(report, merchant_permission):
    merchant = None
    if report and report["offer"]:
        offer = report["offer"]
        merchant = {
            "origin": "merchant_reference",
            "revision": digest(offer),
            "permission": merchant_permission,
            "retrieved": offer["retrieved"],
            "seller": offer["store"],
            "market": offer["country"],
            "variant": offer["variant_id"],
            "variant_confirmed": bool(report["comparison"]["expected_variant"]),
            "same_day": report["offer_check"]["same_day"],
        }
    elif merchant_permission != "unknown":
        raise ValueError("Provide a merchant reference with its permission.")
    return merchant


def prepare(state, actor, meta, kind, capture, report, parent):
    """Normalise first, so discarded provider fields never enter identifiers or the ledger."""
    if set(meta) - FIELDS:
        raise ValueError("Unexpected acquisition fields.")
    origin = meta.get("origin", "unknown")
    if origin not in ("shopper", "research_probe", "unknown"):
        raise ValueError("Only supplied answers and probes belong in project observations.")
    status = meta.get("status", "observed")
    if status not in ("observed", *MISSING) or (status == "observed") != bool(report):
        raise ValueError("Choose a valid attempt result.")
    permission = meta.get("permission", "unknown")
    merchant_permission = meta.get("merchant_permission", "unknown")
    for use in (permission, merchant_permission):
        if use not in ("unknown", "public", "authorised"):
            raise ValueError("Unknown permission for this project review.")
    retry, correction = meta.get("retry_of"), meta.get("correction_of")
    if retry is not None and correction is not None:
        raise ValueError("Choose a retry or a correction.")
    reference = capture.get("reference", "")
    source = digest([kind, reference]) if reference else None
    if meta and not source and "id" not in meta:
        raise ValueError("Supply a stable ID for this manual collection attempt.")
    identity = identifier(meta["id"]) if "id" in meta else source or key()
    assignment = identifier(meta.get("assignment", identity))
    repetition = meta.get("repetition", 1)
    if type(repetition) is not int or not 1 <= repetition <= 1000000:
        raise ValueError("Repetition must be a positive integer up to one million.")
    reason = text(meta.get("reason", ""), 500, blank=bool(report)).strip()
    if report and reason:
        raise ValueError("Only unsuccessful attempts have a failure reason.")
    sampling = {k: text(meta.get(k, ""), 300, blank=True).strip() for k in SAMPLING}
    events = state.get("observations", [])
    linked = None
    if retry is not None or correction is not None:
        linked = find(events, identifier(retry if retry is not None else correction))
        assignment = identifier(meta.get("assignment", linked["assignment"]))
        if assignment != linked["assignment"] or parent != linked["parent"]:
            raise ValueError("Keep the original assignment and retest link.")
        if retry is not None:
            check_retry(linked, capture, meta)
            origin, repetition = linked["origin"], linked["repetition"]
            sampling = {k: linked[k] for k in SAMPLING}
        elif source != linked["source_id"] or kind != linked["kind"]:
            raise ValueError("Correct the same source and provider run.")
    if origin == "shopper" and kind in ("responses", "profound", "serpapi"):
        raise ValueError("Tracked and API exports cannot establish a shopper interaction.")
    if report and origin != "shopper" and report["comparison"]["feedback"] and meta:
        raise ValueError("Only a shopper interaction can carry direct shopper feedback.")
    event = {
        "schema": "observation/v1",
        "id": identity,
        "assignment": assignment,
        "repetition": repetition,
        "retry_of": retry,
        "correction_of": correction,
        "parent": parent,
        "origin": origin,
        "purpose": "project_review",
        "permission": permission,
        "kind": kind,
        "source_id": source,
        "reference": reference,
        "surface": capture["surface"],
        "market": capture["market"],
        "question": capture["question"],
        "captured": capture["captured"],
        "source_time": capture.get("source_time") or None,
        "model": capture.get("model", ""),
        "context": capture.get("context", ""),
        "status": status,
        "reason": reason,
        "merchant": merchant_reference(report, merchant_permission),
        **sampling,
    }
    evidence = [capture, report["comparison"] if report else None]
    fingerprint = digest([event, evidence])
    for old in events:
        if old["id"] == identity:
            if old["fingerprint"] != fingerprint:
                raise ValueError("Attempt changed. Save a linked correction with a fresh ID.")
            return old, True
    if linked:
        if any(e["retry_of"] == linked["id"] or e["correction_of"] == linked["id"] for e in events):
            raise ValueError("Only the latest attempt can be retried or corrected.")
    elif any(e["assignment"] == assignment for e in events):
        raise ValueError("Choose a new assignment or link a retry or correction.")
    if source and not correction and any(e["source_id"] == source for e in events):
        raise ValueError("Provider run already recorded. Use its original ID or a correction.")
    return {
        **event,
        "fingerprint": fingerprint,
        "collector": actor,
        "recorded": now(),
        "revision": state["revision"] + 1,
        "artefact": None,
    }, False
