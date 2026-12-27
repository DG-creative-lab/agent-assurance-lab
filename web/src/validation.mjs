// Replay only. No decisions depend on the target, split or recorded latency.
export const policies = {
  actor: "Assistant",
  validator: "Blind validator",
  selective: "Check citations",
  dual: "Check everything",
  scope: "Assistant + variant rule",
};
export const defaults = {
  precision: 95,
  recall: 90,
  ask: 80,
  search: 80,
  p95: 6000,
};

export function replay({ actor, validator, context }, policy) {
  if (!(policy in policies)) throw new Error("Unknown policy");
  let calls = [actor],
    choice = actor.choice;
  if (policy === "validator") {
    calls = [validator];
    choice = validator.choice;
  }
  if (
    policy === "dual" ||
    (policy === "selective" && choice.startsWith("cite_"))
  ) {
    calls.push(validator);
    if (choice !== validator.choice) choice = "hold";
  }
  if (
    policy === "scope" &&
    choice.startsWith("cite_") &&
    /\b(?:multiple|distinct|different|several|two|three) (?:sizes|versions|variants|models)\b/i.test(
      context,
    ) &&
    !/\b(?:selected|chosen|owns|has chosen)\b/i.test(context)
  )
    choice = "ask_variant";
  return {
    choice,
    calls: calls.length,
    ms: calls.reduce((s, c) => s + c.ms, 0),
    // Standard uncached USD per million tokens, accumulated in microdollars.
    cost: calls.reduce((s, c) => s + c.input_tokens + 5 * c.output_tokens, 0),
  };
}

const percent = (n, d) => (d ? (100 * n) / d : null);
export function score(rows, policy) {
  const cases = rows.map((row) => ({ ...row, ...replay(row, policy) }));
  const count = (fn) => cases.filter(fn).length;
  const correct = (r) => r.expected === r.choice;
  const cited = (r) => r.choice.startsWith("cite_");
  const right = count((r) => cited(r) && correct(r));
  const recall = (prefix) =>
    percent(
      count((r) => r.expected.startsWith(prefix) && correct(r)),
      count((r) => r.expected.startsWith(prefix)),
    );
  const times = cases.map((r) => r.ms).sort((a, b) => a - b);
  return {
    policy,
    cases,
    correct: count(correct),
    total: cases.length,
    precision: percent(right, count(cited)),
    recall: recall("cite_"),
    ask: recall("ask_"),
    search: recall("search"),
    wrongAsks: count((r) => r.choice.startsWith("ask_") && !correct(r)),
    wrongCites: count((r) => cited(r) && !correct(r)),
    calls: cases.reduce((s, c) => s + c.calls, 0),
    p95: times[Math.ceil(times.length * 0.95) - 1] ?? null,
    perThousand: cases.length
      ? cases.reduce((s, c) => s + c.cost, 0) / cases.length / 1000
      : null,
  };
}
export function meets(metrics, limits) {
  return Object.keys(defaults).every(
    (k) =>
      metrics[k] !== null &&
      Number.isFinite(limits[k]) &&
      (k === "p95" ? metrics[k] <= limits[k] : metrics[k] >= limits[k]),
  );
}
export function select(rows, limits) {
  const development = rows.filter((r) => r.split === "development");
  const scores = Object.keys(policies).map((p) => score(development, p));
  const eligible = scores.filter((s) => meets(s, limits));
  const candidate = eligible.sort(
    (a, b) =>
      a.perThousand - b.perThousand ||
      a.wrongAsks - b.wrongAsks ||
      b.correct - a.correct,
  )[0];
  return { scores, candidate: candidate?.policy ?? null };
}
