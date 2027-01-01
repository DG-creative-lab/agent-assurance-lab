import * as z from "zod/mini";
import { obj, list, s, n, b } from "./schema";
export const merchant = obj({
  cases: list(
    obj({
      q: n,
      channel: s,
      repeat: n,
      question: s,
      product: s,
      claim: s,
      sources: list(obj({ file: s, source: s, cited: b, passage: s })),
      expected: s,
    }),
  ),
  runs: list(
    obj({
      index: n,
      calls: list(
        obj({
          elapsed_ms: n,
          usage: obj({ requests: n, input_tokens: n, output_tokens: n }),
          served: list(s),
        }),
      ),
      status: s,
      steps: list(
        obj({
          file: s,
          action: s,
          status: s,
          assessment: obj({ verdict: s, reason: s, message: s, quote: s }),
        }),
      ),
      decision: obj({ action: s, reason: s }),
      first_pass: obj({ action: s, reason: s }),
    }),
  ),
}).check(
  z.refine(
    ({ cases, runs }) =>
      cases.length > 0 &&
      cases.length === runs.length &&
      runs.every(
        (run, i) =>
          run.index === i &&
          run.calls.length === run.steps.length &&
          (run.steps.length > 0 ||
            (cases[i]?.sources.length === 0 &&
              !["supports", "contradicts"].includes(run.decision.action))) &&
          run.steps.every(
            (step, j) => step.file === cases[i]?.sources[j]?.file,
          ),
      ),
  ),
);
export type Recording = z.infer<typeof merchant>;
