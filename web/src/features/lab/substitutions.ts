import * as z from "zod/mini";
import { obj, list, dict, s, n, rate } from "./schema";
const comparisonsBeforeSchema = obj({
  n: n,
  review: n,
  hits: n,
  missed: n,
  extra: n,
  precision: z.nullable(rate),
  recall: rate,
  requests: n,
  uncertain: n,
  failed: n,
  input_tokens: n,
  output_tokens: n,
  p95_ms: n,
}).check(
  z.refine(
    (metrics) => (metrics.review === 0) === (metrics.precision === null),
  ),
);
const comparisonsSchema = obj({
  change: s,
  route: s,
  prompt: s,
  source: s,
  before: comparisonsBeforeSchema,
  after: comparisonsBeforeSchema,
  fixed: list(obj({ id: n, product: s, kind: s, rule: s, expected: s })),
  regressions: list(obj({ id: n, product: s, kind: s, rule: s, expected: s })),
  added_reads: list(n),
  saved_reads: list(s),
  token_delta: n,
  status: s,
  blockers: list(s),
});
const studySchema = obj({
  protocol: s,
  corpus: s,
  reference: obj({
    model: s,
    tool: s,
    baseline: s,
    minimal: s,
    skill: s,
    version: s,
    skill_sha256: s,
    schema: s,
  }),
  reference_digest: s,
  candidate: z.nullable(obj({ model: s, skill: s, version: s })),
  candidate_digest: z.nullable(s),
  p95_limit_ms: n,
  min_saving: n,
  study_id: s,
  axis: z.nullable(s),
  release: obj({ status: s, reason: s }),
  comparisons: list(comparisonsSchema).check(z.minLength(1)),
  examples: dict(
    obj({ market: s, product: s, claim: s, previous: s, latest: s }),
  ),
});
export const substitutions = obj({ study: studySchema });
export type Recording = z.infer<typeof substitutions>;
