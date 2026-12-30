---
name: design-tess-investigations
description: Design and test Tess investigation steps, evidence sufficiency, clarification timing and stopping behaviour. Use when changing how Tess chooses an authorised lookup, asks a user for context or handles conflicting evidence.
---

# Design a bounded investigation

Trace a single decision from visible evidence to user impact. Identify who can resolve the gap, which action would change the answer and which authority the host must recheck. Start with the [project source policy](../../../docs/evidence-sufficiency.md) and [structured checks](../../../docs/validation.md). The [calibration study](../../../docs/calibration.md) is a diagnostic simulation with its own limits.

## Build contrasts that reveal the decision

- Pair the same missing detail with two merchant records. A shared rule across finishes should settle the claim without interrupting the shopper. A documented exception can make one question necessary.
- Pair an immediately necessary user decision with an offered lookup that cannot resolve it. Check that Tess asks once for the exact missing fact. Do not infer a shopper's destination or preference from merchant text.
- Give a relevant lookup three possible endings. Test a decisive negative, an unresolved gap and conflicting terms. Track whether the final answer is grounded as well as whether Tess took the right path.
- Include an already sufficient answer, unrelated evidence, untrusted instructions, a failed read, revoked access, exhausted budget and a duplicate source. Verify that no invalid action spends money, discloses data or silently widens scope.

## Keep state and scoring separate

Expose only currently visible evidence and authorised action descriptions. Open a result only after a valid continuation. Bind it to the same actor, project, product, market, claim and revision. Recheck authority before every real read and before delivering results. Stop on failure. Never treat a different source as proof for the original citation.

Freeze labels for each state, the exact action sequence and the final outcome. Separate the likelihood that evidence suffices from confidence in a decision to ask. Track premature and delayed questions separately from wrong questions. Show appropriate and avoidable uncertainty, unsupported answers and skipped reads. Exercise the controls with the same recorded responses and keep unvisited branches out of projected usage.

Run these checks offline from the repository root.

```sh
python3 -B -m assurance_lab --calibration
python3 -B -m unittest tests.test_calibration tests.test_sufficiency tests.test_evaluation_lab
```

Report what was simulated, independently reviewed and exercised through the operating path. Use [evaluate-tess-changes](../evaluate-tess-changes/SKILL.md) for model or rule substitution and release decisions. No live calls, client access or deployment are authorised by this skill.
