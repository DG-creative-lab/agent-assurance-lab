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
  sources: dict(obj({ merchant: s, title: s, text: s, url: s, date: s })),
  cases: list(
    obj({
      id: s,
      claim: s,
      start: s,
      menu: list(s),
      seed: s,
      split: s,
      market: s,
      anchors: list(s),
    }),
  ),
});
const reviewsSchema = obj({
  x: dict(obj({ action: s, reason: s, verdict: s, why: s })),
  y: dict(obj({ action: s, reason: s, verdict: s, why: s })),
});
const rowsSchema = obj({
  id: s,
  round: n,
  arm: s,
  action: s,
  plan: obj({ action: s, finding: s, quote: s, reason: s }),
  decision: obj({ finding: s, quote: s, reason: s, action: optional(s) }),
  finding: s,
  route: b,
  answer: b,
  passed: b,
  issues: list(s),
  missing: list(s),
});
const splitsChangesSchema = obj({
  corrected: list(list(z.union([n, s]))),
  regressed: list(list(z.union([n, s]))),
  changed: list(list(z.union([n, s]))),
  repeated: list(s),
  merchants: list(s),
  retest: b,
});
const splitsScoresOrdinarySchema = obj({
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
  complete_quotes: n,
  unnecessary_questions: n,
  missed_questions: n,
  requests: n,
  tokens: n,
  failed: n,
  p95_ms: n,
});
const splitsSchema = obj({
  changes: splitsChangesSchema,
  queue: list(
    obj({
      id: s,
      issue: s,
      rounds: obj({ ordinary: list(n), falsify: list(n) }),
      persistent: b,
    }),
  ),
  scores: obj({
    ordinary: splitsScoresOrdinarySchema,
    falsify: splitsScoresOrdinarySchema,
  }),
});
const studySchema = obj({
  panel: panelSchema,
  reviews: reviewsSchema,
  targets: dict(obj({ action: s, verdict: s })),
  rows: list(rowsSchema),
  splits: dict(splitsSchema),
  instruction: s,
  usage: obj({ requests: n, tokens: n, failed: n, p95_ms: n }),
  release: s,
});
export const failures = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      study.panel.cases.every((c) =>
        [c.start, ...c.menu].every((id) =>
          Object.hasOwn(study.panel.sources, id),
        ),
      ) &&
      sameMembers(
        study.panel.cases.map((c) => c.id),
        Object.keys(study.targets),
      ) &&
      study.panel.cases.every(
        (c) =>
          Object.hasOwn(study.splits, c.split) &&
          study.rows.some((r) => r.id === c.id),
      ),
  ),
);
export type Recording = z.infer<typeof failures>;
