import * as z from "zod/mini";
const text = z.string().check(z.refine((v) => v.trim().length > 0));
const rate = z.number().check(z.minimum(0), z.maximum(1));
const duration = z.int().check(z.nonnegative());
const positive = z.int().check(z.positive());
const rates = z.object({ precision: rate, recall: rate });
const score = z
  .object({
    n: positive,
    correct: duration,
    abstentions: duration,
    unsafe: duration,
    failures: duration,
    p95_ms: duration,
    mean_tokens: z.number().check(z.positive()),
    coverage: rate,
    supports: rates,
    contradicts: rates,
  })
  .check(
    z.refine((r) =>
      [r.correct, r.abstentions, r.unsafe, r.failures].every((v) => v <= r.n),
    ),
  );
const read = { ms: duration, input_tokens: positive, output_tokens: positive };
const row = z
  .object({
    ...read,
    arm: text,
    id: text,
    prediction: text,
    reason: z.nullable(text),
    quote: z.nullable(z.string()),
  })
  .check(
    z.refine((r) =>
      r.prediction === "failed"
        ? r.reason === null && r.quote === null
        : r.reason !== null && r.quote !== null,
    ),
  );
const panel = z
  .array(
    z.object({
      id: text,
      expected: text,
      input: z.object({ product: text, claim: text, passage: text }),
    }),
  )
  .check(z.minLength(1));
const studySchema = z.object({
  cases: z.object({ holdout: panel, development: panel }),
  report: z.object({
    gate: z.object({
      status: z.enum(["hold", "eligible for review"]),
      blockers: z.array(text),
      baseline: score,
      candidate: score,
    }),
    binding: z.object({ name: text, model: text, version: text }),
    started: text,
    limits: z.object({
      precision: rate,
      recall: rate,
      coverage: rate,
      min_saving: rate,
      p95_ms: duration,
      mean_tokens: positive,
    }),
    instructions: z.record(text, text),
    development: z.record(text, score),
    digests: z.record(text, text),
    winner: text,
    gepa_choice: text,
    requests: positive,
    budget: positive,
    rows: z.array(row).check(z.minLength(1)),
    reflections: z.array(z.object(read)).check(z.minLength(1)),
  }),
});
export type SkillStudy = z.infer<typeof studySchema>;
export type Score = z.infer<typeof score>;
// Python verifies the replay. Check display prerequisites without re-serialising the export.
export function parseSkillStudy(studyJson: unknown): SkillStudy | null {
  if (typeof studyJson !== "string") return null;
  let raw: unknown;
  try {
    raw = JSON.parse(studyJson);
  } catch {
    return null;
  }
  const parsed = studySchema.safeParse(raw);
  if (!parsed.success) return null;
  const { cases, report } = parsed.data;
  const {
    gate,
    instructions,
    development,
    digests,
    winner,
    gepa_choice,
    requests,
    budget,
    rows,
    reflections,
  } = report;
  const arms = Object.keys(instructions);
  if (
    gate.status !== (gate.blockers.length ? "hold" : "eligible for review") ||
    gate.baseline.n !== cases.holdout.length ||
    gate.candidate.n !== cases.holdout.length ||
    winner === "baseline" ||
    !["baseline", "manual", winner, gepa_choice].every((a) =>
      arms.includes(a),
    ) ||
    Object.keys(development).length !== arms.length ||
    !arms.every(
      (a) =>
        Object.hasOwn(digests, a) &&
        development[a]?.n === cases.development.length,
    ) ||
    requests !== rows.length + reflections.length ||
    requests > budget ||
    !rows.every((r) => arms.includes(r.arm))
  )
    return null;
  const ids = new Set(cases.holdout.map((c) => c.id));
  if (
    ids.size !== cases.holdout.length ||
    !cases.holdout.every((c) => {
      const pair = rows.filter((r) => r.id === c.id);
      return (
        pair.length === 2 &&
        ["baseline", winner].every((a) => pair.some((r) => r.arm === a))
      );
    })
  )
    return null;
  return parsed.data;
}
