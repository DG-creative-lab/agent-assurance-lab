import * as z from "zod/mini";
import { obj, list, dict, optional, s, n, b, sameMembers } from "./schema";
const counts = obj({
  cases: n,
  matches: n,
  families: n,
  complete: n,
  wrong_decisive: n,
  missed_decisive: n,
  failures: n,
  quote_flags: n,
});
export const challenges = obj({
  panel: obj({
    version: s,
    market: s,
    captured: s,
    groups: list(
      obj({
        id: s,
        topic: s,
        product: s,
        kind: s,
        passage: optional(s),
        source: optional(
          obj({ q: n, channel: s, repeat: n, file: s, source: s, cited: b }),
        ),
        variants: list(
          obj({
            claim: optional(s),
            expected: s,
            why: s,
            anchors: list(s),
            id: s,
            passage: optional(s),
          }),
        ),
        claim: optional(s),
      }),
    ),
  }),
  recorded: obj({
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
      total: counts,
      by_kind: obj({ merchant: counts, fictional: counts, control: counts }),
      outcomes: dict(
        obj({ match: b, prediction: s, missing_anchors: list(s) }),
      ),
    }),
  }),
}).check(
  z.refine(({ panel, recorded }) => {
    const ids = panel.groups.flatMap((g) => g.variants.map((v) => v.id));
    return (
      sameMembers(
        ids,
        recorded.report.rows.map((r) => r.id),
      ) &&
      sameMembers(ids, Object.keys(recorded.analysis.outcomes)) &&
      ids.length === recorded.analysis.total.cases
    );
  }),
);
export type Recording = z.infer<typeof challenges>;
