import { tokenCount } from "./readerVersions.mjs";

const text = (value) => typeof value === "string" && value.trim().length > 0;
const list = (value) => Array.isArray(value) && value.length > 0;
const record = (value) =>
  value !== null && typeof value === "object" && !Array.isArray(value);
const rate = (value) => Number.isFinite(value) && value >= 0 && value <= 1;
const duration = (value) => Number.isSafeInteger(value) && value >= 0;

function completeScore(score, size) {
  return (
    score?.n === size &&
    [score.correct, score.abstentions, score.unsafe, score.failures].every(
      (n) => Number.isInteger(n) && n >= 0 && n <= size,
    ) &&
    duration(score.p95_ms) &&
    Number.isFinite(score.mean_tokens) &&
    score.mean_tokens > 0 &&
    rate(score.coverage) &&
    [score.supports, score.contradicts].every(
      (s) => rate(s?.precision) && rate(s?.recall),
    )
  );
}

function completeRead(row) {
  return (
    duration(row?.ms) &&
    tokenCount(row.input_tokens) &&
    tokenCount(row.output_tokens)
  );
}

function completePanel(
  { rows, reflections, requests, budget, winner },
  panel,
  arms,
) {
  if (
    !list(rows) ||
    !list(reflections) ||
    requests !== rows.length + reflections.length ||
    !Number.isSafeInteger(budget) ||
    requests > budget ||
    !reflections.every(completeRead) ||
    !rows.every(
      (r) =>
        completeRead(r) &&
        arms.includes(r.arm) &&
        text(r.id) &&
        text(r.prediction) &&
        (r.prediction === "failed"
          ? r.reason === null && r.quote === null
          : text(r.reason) && typeof r.quote === "string"),
    )
  )
    return false;

  return panel.every((c) => {
    if (
      ![
        c?.id,
        c?.expected,
        c?.input?.product,
        c?.input?.claim,
        c?.input?.passage,
      ].every(text)
    )
      return false;
    const pair = rows.filter((row) => row.id === c.id);
    return (
      pair.length === 2 &&
      ["baseline", winner].every((arm) => pair.some((row) => row.arm === arm))
    );
  });
}

// Check what the view needs to render. The server owns replay and qualification.
export function parseSkillStudy(studyJson) {
  if (typeof studyJson !== "string") return null;
  let study;
  try {
    study = JSON.parse(studyJson);
  } catch {
    return null;
  }
  const { cases, report } = study ?? {};
  if (!list(cases?.holdout) || !list(cases.development) || !record(report))
    return null;
  const { gate, limits, binding, instructions, development, digests, winner } =
    report;
  if (
    ![binding?.name, binding?.model, binding?.version, report.started].every(
      text,
    ) ||
    ![
      limits?.precision,
      limits?.recall,
      limits?.coverage,
      limits?.min_saving,
    ].every(rate) ||
    !duration(limits.p95_ms) ||
    !tokenCount(limits.mean_tokens) ||
    !Array.isArray(gate?.blockers) ||
    !gate.blockers.every(text) ||
    gate.status !== (gate.blockers.length ? "hold" : "eligible for review") ||
    !completeScore(gate.baseline, cases.holdout.length) ||
    !completeScore(gate.candidate, cases.holdout.length)
  )
    return null;

  if (![instructions, development, digests].every(record)) return null;
  const arms = Object.keys(instructions);
  if (
    winner === "baseline" ||
    !["baseline", "manual", winner, report.gepa_choice].every((arm) =>
      arms.includes(arm),
    ) ||
    Object.keys(development).length !== arms.length ||
    !arms.every(
      (arm) =>
        text(instructions[arm]) &&
        text(digests[arm]) &&
        completeScore(development[arm], cases.development.length),
    ) ||
    !completePanel(report, cases.holdout, arms)
  )
    return null;
  return study;
}
