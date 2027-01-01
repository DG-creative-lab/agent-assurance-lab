import * as z from "zod/mini";
import {
  sameMembers,
  obj,
  list,
  dict,
  optional,
  s,
  n,
  b,
  rate,
} from "./schema";
const panelSchema = obj({
  compiled: s,
  sources: dict(obj({ merchant: s, url: s, title: s, text: s })),
  cases: list(
    obj({ id: s, topic: s, market: s, claim: s, start: s, menu: list(s) }),
  ),
});
const reviewsSchema = obj({
  x: dict(obj({ action: s, reason: s, verdict: s })),
  y: dict(obj({ action: s, reason: s, verdict: s })),
});
const tracesDecisionSchema = obj({
  finding: s,
  quote: s,
  reason: s,
  prediction: optional(s),
  falsifier: optional(s),
  action: optional(s),
});
const tracesSchema = obj({
  id: s,
  round: n,
  arm: s,
  action: s,
  plan: obj({
    prediction: s,
    falsifier: s,
    action: s,
    finding: s,
    quote: s,
    reason: s,
  }),
  finding: s,
  decision: tracesDecisionSchema,
  outcome: s,
  route: b,
  answer: b,
  passed: b,
});
const scoresAloneSchema = obj({
  trials: n,
  matched: n,
  eligible: n,
  answers: n,
  judged: n,
  wrong_decisive: n,
  unresolved: n,
  questions: n,
  opened: n,
  needed: n,
  hits: n,
  precision: rate,
  recall: rate,
  extra: n,
  skipped: n,
  wrong_source: n,
  flips: list(s),
  refuted: n,
  requests: n,
  tokens: n,
  failed: n,
  p95_ms: n,
});
const evidenceSchema = obj({
  cases: n,
  merchants: list(s),
  corrections: list(s),
  regressions: list(s),
  repeated: list(s),
  benefiting_merchants: list(s),
});
const studySchema = obj({
  panel: panelSchema,
  reviews: reviewsSchema,
  labels: dict(obj({ action: s, verdict: s })),
  ideas: dict(obj({ lesson: s, boundary: s, test: s })),
  traces: list(tracesSchema),
  scores: obj({ alone: scoresAloneSchema, lesson: scoresAloneSchema }),
  evidence: dict(evidenceSchema),
  changes: obj({ corrected: list(s), regressed: list(s), changed: list(s) }),
  predictions: obj({
    eligible: n,
    toward: list(z.tuple([s, n])),
    away: list(z.tuple([s, n])),
  }),
  usage: obj({ requests: n, tokens: n, failed: n, p95_ms: n }),
  release: s,
});
export const falsification = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      study.panel.cases.every((c) =>
        [c.start, ...c.menu].every((id) =>
          Object.hasOwn(study.panel.sources, id),
        ),
      ) &&
      sameMembers(
        study.panel.cases.map((c) => c.id),
        Object.keys(study.labels),
      ) &&
      Object.entries(study.scores).every(
        ([arm, score]) =>
          score.trials === study.traces.filter((r) => r.arm === arm).length,
      ),
  ),
);
export type Recording = z.infer<typeof falsification>;
