# 0004 · Separate external reality, knowledge and adaptation

**Accepted design for Phase 0.** Applies to the local pilot and its planned evolution. [Canonical map](../learning-system.md) · [Technical architecture](../architecture.md)

## Decision

Treat the external environment as partially observable. Represent what Tess knows explicitly and version how that knowledge was acquired. Keep operational capabilities and evaluation authority separate within the harness. Test commercial, knowledge and harness changes against different outcomes.

The [knowledge contracts](../knowledge-contracts.md) define evidence boundaries, two connected ontologies, revision and compaction. The [evaluation design](../evaluation.md) defines what must remain fixed for each comparison. These are design contracts for later implementation. They grant no new authority.

## Why

The original two-loop explanation grouped knowledge revision with merchant intervention. Tess can correct a mistaken belief while the merchant changes nothing. Likewise, a change to sampling can make visibility appear to improve with no change to the world. Separate inputs and clocks make these distinctions reviewable.

## Consequences

- Retain the [modular monolith](0001-modular-monolith.md), consumer-owned ports, local pilot and synthetic evaluation boundaries. Logical stores need no new services or database choices at this stage.
- Keep original evidence and earlier assessments addressable under current access. Treat labels as provisional until independently adjudicated. The operational agent cannot change acceptance thresholds, test labels or release permissions.
- Start with an observation contract and a single offer journey. Keep validation memory as one input to improvement. Avoid promoting project material to shared intelligence by default.
- Preserve existing Step 0–6 delivery evidence. The [phase plan](../roadmap.md) orders the next engineering decisions. Hosted identity and protection of client data remain independent prerequisites.

Revisit this decision if a proposed change cannot be attributed to the evidence, knowledge or operating mechanism that produced it, or if isolation needs exceed the current process boundary.
