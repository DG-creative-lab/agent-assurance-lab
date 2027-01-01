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
  rate,
} from "./schema";
const scoresManualSchema = obj({
  exact: n,
  errors: dict(s),
  failed: list(s),
  reviews: n,
  missed: list(s),
  false_alerts: list(s),
  precision: nullable(rate),
  recall: rate,
  calls: n,
  tokens: n,
  p95_ms: nullable(n),
});
const scoresSchema = obj({
  manual: scoresManualSchema,
  offline: scoresManualSchema,
  simple: scoresManualSchema,
  skill: scoresManualSchema,
});
const casesSnapshotEventSchema = obj({
  origin: s,
  market: s,
  surface: s,
  target: s,
  seller: s,
  question: s,
  captured: s,
  expected_sku: s,
  selected_sku: s,
  currency: s,
  quoted: s,
  landed: s,
  landing_date: s,
});
const casesSnapshotSchema = obj({
  event: casesSnapshotEventSchema,
  earlier: obj({ a: optional(casesSnapshotEventSchema) }),
  replaces: nullable(casesSnapshotEventSchema),
});
const casesOfflineSchema = obj({
  policy: s,
  route: s,
  partner: optional(nullable(s)),
  statement: optional(s),
  reason: s,
  challenge: optional(s),
});
const casesSchema = obj({
  id: s,
  snapshot: casesSnapshotSchema,
  offline: casesOfflineSchema,
  simple: obj({ route: s, partner: s, reason: s, challenge: s }),
  skill: obj({ route: s, partner: s, reason: s, challenge: s }),
});
const studySchema = obj({
  labels: dict(s),
  routes: obj({
    manual: dict(s),
    offline: dict(s),
    simple: dict(s),
    skill: dict(s),
  }),
  scores: scoresSchema,
  skill_flips: list(s),
  cases: list(casesSchema),
  release: s,
});
export const formation = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      sameMembers(
        study.cases.map((c) => c.id),
        Object.keys(study.labels),
      ) &&
      Object.values(study.routes).every((r) =>
        sameMembers(Object.keys(r), Object.keys(study.labels)),
      ),
  ),
);
export type Recording = z.infer<typeof formation>;
