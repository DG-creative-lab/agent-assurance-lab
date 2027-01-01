import * as z from "zod/mini";
import {
  obj,
  list,
  dict,
  nullable,
  optional,
  s,
  n,
  b,
  sameMembers,
} from "./schema";
const row = obj({
  question: s,
  passage: s,
  supported: b,
  expected: nullable(s),
  decisions: dict(obj({ use: b, correct: b })),
});
export const experiment = obj({
  protocol: s,
  model: nullable(s),
  seed: n,
  instructions: dict(nullable(s)),
  selection: nullable(
    obj({ policy: s, validation: list(n), winner: n, metric_calls: n }),
  ),
  proposals: list(s),
  training_correct: optional(list(n)),
  reader_calls: n,
  scores: dict(obj({ correct: n, unsupported: n, missed: n })),
  rows: list(row),
  usage: optional(obj({ requests: n, input_tokens: n, output_tokens: n })),
  served_models: optional(list(s)),
}).check(
  z.refine(
    (r) =>
      r.rows.length > 0 &&
      r.rows.every((v) =>
        sameMembers(Object.keys(v.decisions), Object.keys(r.scores)),
      ) &&
      Object.values(r.scores).every(
        (v) => v.correct >= 0 && v.correct <= r.rows.length,
      ),
  ),
);
export const memory = obj({
  gemma: experiment,
  openai: experiment,
  transfer: experiment,
});
export type Recording = z.infer<typeof memory>;
