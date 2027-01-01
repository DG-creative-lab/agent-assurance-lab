import * as z from "zod/mini";
import { obj, list, dict, nullable, s, n, b, rate } from "./schema";
const casesRunsMinimalSchema = obj({
  calls: n,
  tokens: n,
  ms: n,
  failed: n,
  answer: s,
  correct: b,
  records_cited: b,
  path: b,
  early: b,
  extra: n,
  missed: b,
  deferred: b,
  unsupported: b,
  steps: list(
    obj({
      action: s,
      reason: s,
      citations: list(obj({ source: s, quote: s })),
    }),
  ),
});
const casesRunsSchema = obj({
  minimal: casesRunsMinimalSchema,
  skill: casesRunsMinimalSchema,
  lesson: casesRunsMinimalSchema,
  both: casesRunsMinimalSchema,
});
const casesSchema = obj({
  id: s,
  claim: s,
  records: list(s),
  answer: s,
  stop: n,
  needs: list(n),
  why: s,
  runs: casesRunsSchema,
});
const totalsMinimalSchema = obj({
  calls: n,
  tokens: n,
  failed: n,
  correct: n,
  path: n,
  early: n,
  extra: n,
  missed: n,
  deferred: n,
  unsupported: n,
  p95_ms: n,
  precision: rate,
  recall: rate,
});
const totalsSchema = obj({
  minimal: totalsMinimalSchema,
  skill: totalsMinimalSchema,
  lesson: totalsMinimalSchema,
  both: totalsMinimalSchema,
});
const triageSchema = obj({
  id: s,
  event: s,
  update: nullable(s),
  before: obj({
    expected: s,
    choice: obj({ route: s, reason: s, challenge: s }),
    match: b,
  }),
  after: obj({
    expected: s,
    choice: obj({ route: s, reason: s, challenge: s }),
    match: b,
  }),
});
const bindingSchema = obj({
  version: s,
  model: s,
  panel: s,
  draft: s,
  instructions: obj({ minimal: s, skill: s, lesson: s, both: s }),
  triage: s,
  skills: dict(list(s)),
  limit: n,
});
const studySchema = obj({
  cases: list(casesSchema),
  totals: totalsSchema,
  comparisons: list(
    obj({
      base: s,
      arm: s,
      corrected: list(s),
      regressed: list(s),
      new_failure: b,
      retest: b,
    }),
  ),
  triage: list(triageSchema),
  review_usage: obj({ calls: n, tokens: n, ms: n, failed: n }),
  release: s,
  usage: obj({ calls: n, tokens: n, ms: n, failed: n }),
  binding: bindingSchema,
  lesson: s,
  recording: s,
  started: s,
});
export const lessons = obj({ study: studySchema }).check(
  z.refine(
    ({ study }) =>
      study.cases.length > 0 &&
      study.triage.length > 0 &&
      study.comparisons.length > 0 &&
      study.comparisons.every(
        (c) =>
          Object.hasOwn(study.totals, c.base) &&
          Object.hasOwn(study.totals, c.arm),
      ),
  ),
);
export type Recording = z.infer<typeof lessons>;
