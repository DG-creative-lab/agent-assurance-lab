import * as z from "zod/mini";
import { obj, list, s, n, b, rate } from "./schema";
const metrics = obj({
  n: n,
  review: n,
  hits: n,
  missed: n,
  extra: n,
  precision: rate,
  recall: rate,
  requests: n,
  uncertain: n,
  failed: n,
  input_tokens: n,
  output_tokens: n,
  p95_ms: n,
});
const pair = obj({ priority: s, used_model: b });
const compare = obj({
  before: metrics,
  after: metrics,
  fixed: list(obj({ id: s, product: s, kind: s, rule: s, expected: s })),
  regressions: list(s),
  added_reads: list(s),
  saved_reads: list(s),
  token_delta: n,
  status: s,
  blockers: list(s),
});
export const transfer = obj({
  study: obj({
    binding: obj({
      version: s,
      corpus: s,
      reviews: s,
      model: s,
      baseline: s,
      tool: s,
      minimal: s,
      schema: s,
      routes: list(s),
    }),
    recording: s,
    started: s,
    cases: list(
      obj({
        id: s,
        kind: s,
        merchant: s,
        sources: list(list(s)),
        input: obj({ market: s, product: s, claim: s, previous: s, latest: s }),
        basis: s,
        expected: s,
        reviews: list(obj({ label: s, quote: s, reason: s })),
        agreed: b,
        rule: s,
        reads: list(
          obj({
            result: obj({ verdict: s, quote: s }),
            decisions: obj({
              original: pair,
              scoped_change: pair,
              full: pair,
              delegate_changes: pair,
            }),
          }),
        ),
      }),
    ),
    disputed: list(s),
    flips: obj({
      original: list(s),
      scoped_change: list(s),
      full: list(s),
      delegate_changes: list(s),
    }),
    verdict_flips: list(s),
    scores: list(
      obj({
        metrics: obj({
          original: metrics,
          scoped_change: metrics,
          full: metrics,
          delegate_changes: metrics,
        }),
        comparisons: obj({
          scoped_change: compare,
          full: compare,
          delegate_changes: compare,
        }),
      }),
    ),
    release: s,
  }),
}).check(
  z.refine(
    ({ study }) =>
      study.scores.length > 0 &&
      study.cases.length > 0 &&
      study.cases.every((c) => c.reads.length === study.scores.length) &&
      study.scores.every((r) =>
        Object.values(r.metrics).every((m) => m.n === study.cases.length),
      ),
  ),
);
export type Recording = z.infer<typeof transfer>;
