import * as z from "zod/mini";
import { obj, list, nullable, optional, s, n } from "./schema";
const runRowsSchema = obj({
  split: s,
  question: s,
  context: s,
  remaining_lookup: nullable(s),
  passages: obj({ cite_1: optional(s), cite_2: optional(s) }),
  expected: s,
  actor: obj({
    choice: s,
    ms: n,
    requests: n,
    input_tokens: n,
    output_tokens: n,
  }),
  validator: obj({
    choice: s,
    ms: n,
    requests: n,
    input_tokens: n,
    output_tokens: n,
  }),
});
const runSchema = obj({
  version: s,
  model: s,
  digest: s,
  prompts: obj({ actor: s, validator: s }),
  rows: list(runRowsSchema),
});
export const validation = obj({ run: runSchema }).check(
  z.refine(({ run }) =>
    ["development", "holdout"].every((split) =>
      run.rows.some((r) => r.split === split),
    ),
  ),
);
export type Recording = z.infer<typeof validation>;
