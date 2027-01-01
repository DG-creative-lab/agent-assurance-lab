import * as z from "zod/mini";
import { sameMembers, obj, list, dict, nullable, s, n } from "./schema";
const runRowsSchema = obj({
  group: s,
  question: s,
  expected: nullable(n),
  ranks: dict(list(n)),
  decisions: dict(obj({ source: nullable(n), outcome: s })),
});
const runSchema = obj({
  protocol: s,
  panel_sha256: s,
  documents: dict(list(s)),
  model: s,
  reader_calls: n,
  retrieval: obj({
    literal: obj({ first: n, three: n, empty: n }),
    expanded: obj({ first: n, three: n, empty: n }),
  }),
  scores: dict(
    obj({
      search: s,
      correct: n,
      unsupported: n,
      retrieval_misses: n,
      reader_misses: n,
    }),
  ),
  instructions: dict(s),
  rows: list(runRowsSchema),
  usage: obj({ requests: n, input_tokens: n, output_tokens: n }),
  served_models: list(s),
});
const probeSchema = obj({
  protocol: s,
  model: s,
  rows: list(
    obj({
      question: s,
      clarified: s,
      expected: n,
      results: dict(dict(nullable(n))),
    }),
  ),
  usage: obj({ requests: n, input_tokens: n, output_tokens: n }),
  served_models: list(s),
});
export const retrieval = obj({ run: runSchema, probe: probeSchema }).check(
  z.refine(
    ({ run, probe }) =>
      run.rows.length > 0 &&
      run.rows.every((row) =>
        sameMembers(Object.keys(row.decisions), Object.keys(run.scores)),
      ) &&
      probe.rows.every((p) => run.rows.some((r) => r.question === p.question)),
  ),
);
export type Recording = z.infer<typeof retrieval>;
