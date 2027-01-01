import * as z from "zod/mini";
import {
  sameMembers,
  obj,
  list,
  dict,
  nullable,
  optional,
  s,
  n,
  b,
  rate,
} from "./schema";
const foldsSchema = obj({
  merchant: s,
  reformatted: list(s),
  notes: dict(s),
  condition: obj({ feature: s, cut: n, side: s }),
  flagged: list(s),
  errors: list(s),
  alerts: list(s),
});
const scoresAlertsSchema = obj({
  checks: n,
  found: list(s),
  missed: list(s),
  unnecessary: list(s),
  precision: nullable(rate),
  recall: rate,
});
const handoffSimpleSchema = obj({
  alert_precision: n,
  alert_recall: n,
  false_alerts: list(s),
  missed: list(s),
  exact: n,
  failed: list(s),
  patterns: list(s),
  pattern_precision: n,
  pattern_recall: n,
});
const handoffSchema = obj({
  simple: handoffSimpleSchema,
  skill: handoffSimpleSchema,
  corrected: list(s),
  regressed: list(s),
  flips: list(s),
});
const repeatSchema = obj({
  references: dict(nullable(s)),
  original: dict(s),
  rounds: list(
    obj({
      original: handoffSchema,
      blind: handoffSchema,
      routes: dict(dict(s)),
    }),
  ),
  offline: handoffSimpleSchema,
  unstable: dict(list(s)),
  usage: dict(obj({ requests: n, tokens: n, failed: n, p95_ms: n })),
});
const mixedAssessmentsSchema = obj({
  x: obj({
    grounded: b,
    bounded: b,
    testable: b,
    applicable: list(s),
    reason: s,
  }),
  y: obj({
    grounded: b,
    bounded: b,
    testable: b,
    applicable: list(s),
    reason: s,
  }),
});
const mixedScoresSchema = obj({
  exact: n,
  total: n,
  corrected: list(s),
  regressed: list(s),
  errors: list(s),
  failed: list(s),
  grounded: optional(b),
  applicable: optional(list(s)),
  disputed: optional(list(s)),
  applied: optional(list(s)),
  overreach: optional(list(s)),
  missed: optional(list(s)),
  improved_in_scope: optional(list(s)),
});
const mixedSchema = obj({
  notes: dict(
    obj({ text: s, url: s, date: s, title: s, market: s, publisher: s }),
  ),
  examples: dict(
    obj({
      claim: s,
      note: obj({
        text: s,
        url: s,
        date: s,
        title: s,
        market: s,
        publisher: s,
      }),
    }),
  ),
  reference: dict(s),
  discoveries: dict(
    obj({
      route: s,
      lesson: s,
      boundary: s,
      test: s,
      citations: list(obj({ source: s, quote: s })),
    }),
  ),
  assessments: dict(mixedAssessmentsSchema),
  results: dict(dict(obj({ verdict: s, reason: s, quote: s, applies: s }))),
  scores: dict(mixedScoresSchema),
});
const reviewsMixedXSchema = obj({
  claims: dict(obj({ quote: s, reason: s, verdict: s })),
  handoffs: optional(dict(obj({ reason: s, verdict: s }))),
});
const reviewsSchema = obj({
  mixed: obj({ x: reviewsMixedXSchema, y: reviewsMixedXSchema }),
  coffee: obj({ x: reviewsMixedXSchema, y: reviewsMixedXSchema }),
});
const studySchema = obj({
  folds: list(foldsSchema),
  scores: obj({
    alerts: scoresAlertsSchema,
    flagged: scoresAlertsSchema,
    reformatted: scoresAlertsSchema,
  }),
  handoff: handoffSchema,
  release: s,
  repeat: repeatSchema,
  mixed: mixedSchema,
  coffee: mixedSchema,
  reviews: reviewsSchema,
  usage: obj({ requests: n, tokens: n, failed: n, p95_ms: n }),
  by_stage: dict(obj({ requests: n, tokens: n, failed: n, p95_ms: n })),
});
export const generalisation = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      study.folds.length > 0 &&
      study.repeat.rounds.length > 0 &&
      [study.mixed, study.coffee].every(
        (p) =>
          Object.hasOwn(p.results, "alone") &&
          Object.values(p.results).every((rows) =>
            sameMembers(Object.keys(p.examples), Object.keys(rows)),
          ),
      ),
  ),
);
export type Recording = z.infer<typeof generalisation>;
