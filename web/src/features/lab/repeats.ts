import * as z from "zod/mini";
import { obj, list, dict, optional, s, n, b, sameMembers } from "./schema";
export const panel = list(
  obj({
    id: s,
    topic: s,
    stage: s,
    source: optional(s),
    section: optional(s),
    input: obj({ product: s, market: s, captured: s, claim: s, passage: s }),
  }),
);
export const repeated = obj({
  report: obj({
    version: s,
    binding: obj({
      name: s,
      version: s,
      digest: s,
      tool: s,
      policy: s,
      model: s,
    }),
    corpus: s,
    started: s,
    rows: list(
      obj({
        request: n,
        round: n,
        id: s,
        input_tokens: n,
        output_tokens: n,
        ms: n,
        result: obj({
          status: s,
          assessment: obj({ verdict: s, reason: s, message: s, quote: s }),
        }),
      }),
    ),
    finished: s,
  }),
  analysis: obj({
    total: obj({
      failed: n,
      split: n,
      stable: n,
      same_reason: n,
      same_quote: n,
      matching_pairs: n,
      assessed_pairs: n,
      cases: n,
      planned_pairs: n,
      requests: n,
      tokens: n,
      p95_ms: n,
    }),
    outcomes: dict(
      obj({
        failed: n,
        split: b,
        stable: b,
        same_reason: b,
        same_quote: b,
        matching_pairs: n,
        assessed_pairs: n,
      }),
    ),
  }),
});
export function complete(
  items: z.infer<typeof panel>,
  saved: z.infer<typeof repeated>,
) {
  const { total, outcomes } = saved.analysis;
  const ids = items.map((r) => r.id),
    reads = saved.report.rows;
  const rounds = new Set(reads.map((r) => r.round));
  return (
    sameMembers(ids, Object.keys(outcomes)) &&
    total.cases === ids.length &&
    total.requests === reads.length &&
    rounds.size > 0 &&
    Array.from(rounds).every((round) =>
      sameMembers(
        ids,
        reads.filter((r) => r.round === round).map((r) => r.id),
      ),
    )
  );
}
export const repeats = obj({ rows: panel, saved: repeated }).check(
  z.refine(({ rows, saved }) => complete(rows, saved)),
);
export type Recording = z.infer<typeof repeats>;
