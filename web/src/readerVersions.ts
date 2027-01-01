// Keep historical checks in a separate group when the procedure is unknown.
export function readerVersion(plan: {
  engine?: string;
  policy?: string;
  model?: string | null;
  tool?: string;
  skill?: string;
  skill_sha256?: string;
}) {
  if (!plan.tool) return "Version unrecorded";
  return [plan.tool, plan.skill, plan.skill_sha256?.slice(0, 8)]
    .filter(Boolean)
    .join(" · ");
}

export function readerGroups<
  T extends {
    plan: {
      engine?: string;
      model?: string | null;
      policy?: string;
      tool?: string;
      skill?: string;
      skill_sha256?: string;
    };
  },
>(rows: T[]) {
  const groups = new Map<string, T[]>();
  for (const row of rows) {
    const { engine, model, policy, tool, skill, skill_sha256 } = row.plan;
    const id = JSON.stringify([
      engine,
      model,
      policy,
      tool,
      skill,
      skill_sha256,
    ]);
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id)?.push(row);
  }
  return groups;
}

export function tokenCount(value: unknown) {
  return typeof value === "number" && Number.isSafeInteger(value) && value > 0
    ? value
    : null;
}

// Observe single-reader receipts within a version and project. Project reviews
// are a warning signal, never independent release labels.
export function readerHealth(
  rows: {
    status: string;
    elapsed_ms?: number | null;
    usage?: {
      input_tokens?: number | null;
      output_tokens?: number | null;
    } | null;
  }[],
  limits: { mean_tokens: number; p95_ms: number },
) {
  const completed = rows.filter((row) => row.status === "assessed");
  const failures = rows.filter((r) =>
    ["failed", "unknown", "discarded"].includes(r.status),
  ).length;
  const times = completed
    .map((r) => r.elapsed_ms)
    .filter((t): t is number => typeof t === "number" && Number.isFinite(t))
    .sort((a, b) => a - b);
  const p95 =
    times.length === completed.length && times.length
      ? times[Math.ceil(0.95 * times.length) - 1]
      : null;
  const tokens = completed.flatMap(({ usage }) => [
    tokenCount(usage?.input_tokens),
    tokenCount(usage?.output_tokens),
  ]);
  const incomplete = tokens.includes(null);
  const mean =
    completed.length && !incomplete
      ? tokens.reduce<number>((total, n) => total + (n ?? 0), 0) /
        completed.length
      : null;
  return {
    failures,
    p95,
    mean,
    inspect:
      failures > 0 ||
      incomplete ||
      (p95 != null && p95 > limits.p95_ms) ||
      (mean != null && mean > limits.mean_tokens),
  };
}
