// Keep historical checks in a separate group when the procedure is unknown.
export function readerVersion(plan) {
  if (!plan.tool) return "Version unrecorded";
  return [plan.tool, plan.skill, plan.skill_sha256?.slice(0, 8)]
    .filter(Boolean)
    .join(" · ");
}

export function readerGroups(rows) {
  const groups = new Map();
  for (const row of rows) {
    const { engine, model, policy, tool, skill, skill_sha256 } = row.plan;
    const id = JSON.stringify([engine, model, policy, tool, skill, skill_sha256]);
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(row);
  }
  return groups;
}
