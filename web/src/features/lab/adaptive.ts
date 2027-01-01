import * as z from "zod/mini";
import {
  sameMembers,
  obj,
  list,
  dict,
  nullable,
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
      market: s,
      claim: s,
      start: s,
      first: s,
      second: s,
      split: s,
    }),
  ),
});
const reviewsSchema = obj({
  x: dict(
    obj({
      after: obj({ finding: s, why: s }),
      before: obj({ action: s, finding: s, why: s }),
    }),
  ),
  y: dict(
    obj({
      after: obj({ finding: s, why: s }),
      before: obj({ action: s, finding: s, why: s }),
    }),
  ),
});
const rowsPathsStopSchema = obj({
  id: s,
  round: n,
  action: s,
  finding: s,
  route: b,
  answer: b,
  passed: b,
  visible_match: b,
  cited_second: b,
  premature: b,
  delayed: b,
  missed_question: b,
  steps: list(s),
});
const rowsPathsSchema = obj({
  stop: rowsPathsStopSchema,
  adaptive: rowsPathsStopSchema,
  always: rowsPathsStopSchema,
  uncertain: rowsPathsStopSchema,
});
const rowsSchema = obj({
  id: s,
  round: n,
  choice: obj({ action: s, reason: s }),
  before: obj({ finding: s, reason: s, source: s, quote: s }),
  after: obj({ finding: s, reason: s, source: s, quote: s }),
  paths: rowsPathsSchema,
});
const splitsScoresSchema = obj({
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
  precision: nullable(rate),
  recall: rate,
  extra: n,
  skipped: n,
  wrong_source: n,
  flips: list(s),
  stage_correct: n,
  stage_judged: n,
  premature: n,
  delayed: n,
  missed_question: n,
  cited_second: n,
  unsupported: n,
  requests: n,
  tokens: n,
  failed: n,
  p95_ms: n,
  journey_p95_ms: n,
});
const splitsChangesSchema = obj({
  corrected: list(list(z.union([n, s]))),
  regressed: list(s),
  missed_recoveries: list(list(z.union([n, s]))),
});
const studySchema = obj({
  panel: panelSchema,
  targets: dict(obj({ action: s, before: s, after: s })),
  reviews: reviewsSchema,
  rows: list(rowsSchema),
  splits: dict(
    obj({ scores: dict(splitsScoresSchema), changes: splitsChangesSchema }),
  ),
  usage: obj({ requests: n, tokens: n, failed: n, p95_ms: n }),
  release: s,
});
export const adaptive = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      sameMembers(
        study.panel.cases.map((c) => c.id),
        Object.keys(study.targets),
      ) &&
      study.panel.cases.every(
        (c) =>
          Object.hasOwn(study.splits, c.split) &&
          [c.start, c.first, c.second].every((k) =>
            Object.hasOwn(study.panel.sources, k),
          ) &&
          study.rows.some((r) => r.id === c.id),
      ) &&
      Object.entries(study.splits).every(([split, group]) =>
        Object.values(group.scores).every(
          (score) =>
            score.trials ===
            study.rows.filter((r) =>
              study.panel.cases.some((c) => c.id === r.id && c.split === split),
            ).length,
        ),
      ),
  ),
);
export type Recording = z.infer<typeof adaptive>;
