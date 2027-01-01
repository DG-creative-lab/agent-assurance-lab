import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { execFileSync } from "node:child_process";
import { expect, test, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { recordings } from "../src/Study";
import { failures } from "../src/features/lab/failures";
import { repeats } from "../src/features/lab/repeats";
import { merchant } from "../src/features/lab/merchant";

const raw: unknown = JSON.parse(
  execFileSync(
    "python3",
    [
      "-B",
      "-c",
      `
import json,sys
from assurance_lab.bootstrap import study_recording
print(json.dumps({k:study_recording(k) for k in sys.argv[1:]}))
`,
      ...recordings.keys(),
    ],
    { cwd: "..", maxBuffer: 8 * 1024 * 1024, encoding: "utf8" },
  ),
);
const fixture = (key: string): unknown =>
  raw && typeof raw === "object" ? Reflect.get(raw, key) : undefined;

test.each([...recordings.keys()])(
  "saved %s opens with no run or write",
  (key) => {
    const View = recordings.get(key);
    if (!View) throw Error("Viewer missing");
    const api = vi.fn(),
      save = vi.fn();
    const html = renderToStaticMarkup(
      <View
        data={fixture(key)}
        api={api}
        save={save}
        setStudy={vi.fn()}
        canRun={true}
      />,
    );
    expect(html.includes('role="alert"')).toBe(false);
    expect(html.length).toBeGreaterThan(100);
    expect(html).not.toMatch(/\bNaN\b|\bundefined\b/);
    expect(api).not.toHaveBeenCalled();
    expect(save).not.toHaveBeenCalled();
  },
);
test("mismatched assignments, missing reads and invalid nested results are unavailable", () => {
  const result = repeats.parse(fixture("repeats"));
  const first = result.rows[0];
  if (!first) throw Error("Empty panel");
  first.id = "unassigned";
  expect(repeats.safeParse(result).success).toBe(false);
  const incomplete = merchant.parse(fixture("merchant"));
  const run = incomplete.runs.pop();
  expect(merchant.safeParse(incomplete).success).toBe(false);
  if (!run) throw Error("Missing run");
  incomplete.runs.push(run);
  Reflect.set(run, "calls", null);
  expect(merchant.safeParse(incomplete).success).toBe(false);
});

import { cost } from "../src/features/lab/cost";
import { discovery } from "../src/features/lab/discovery";

test("a lost cost row or an unavailable saved source invalidates the comparison", () => {
  const snapshot = cost.parse(fixture("cost"));
  const group = Object.values(snapshot.study.scenarios)[0];
  if (!group) throw Error("No cost scenarios");
  const first = Object.values(group)[0];
  if (!first) throw Error("No cost rows");
  first.rows.pop();
  expect(cost.safeParse(snapshot).success).toBe(false);
  const archive = discovery.parse(fixture("discovery"));
  archive.study.documents = {};
  expect(discovery.safeParse(archive).success).toBe(false);
});
import { memory } from "../src/features/lab/memory";
import { substitutions } from "../src/features/lab/substitutions";
test("incomplete comparison arms and impossible scores are unavailable", () => {
  const result = memory.parse(fixture("memory"));
  const row = result.openai.rows[0];
  if (!row) throw Error("No memory results");
  delete row.decisions.Rules;
  expect(memory.safeParse(result).success).toBe(false);
  const comparison = substitutions.parse(fixture("substitutions"));
  const first = comparison.study.comparisons[0];
  if (!first) throw Error("No comparisons");
  first.after.precision = 2;
  expect(substitutions.safeParse(comparison).success).toBe(false);
  comparison.study.comparisons = [];
  expect(substitutions.safeParse(comparison).success).toBe(false);
});

test("failure comparisons require exactly one result per case, method and pass", () => {
  const data = failures.parse(fixture("failures"));
  const { rows } = data.study;
  const index = rows.findIndex(
    (r) => r.id === "A2" && r.arm === "ordinary" && r.round === 2,
  );
  const removed = rows.splice(index, 1)[0];
  if (index < 0 || !removed) throw Error("Missing A2 control");
  expect(rows).toHaveLength(47);
  expect(failures.safeParse(data).success).toBe(false);
  const View = recordings.get("failures");
  if (!View) throw Error("Missing failure viewer");
  const html = renderToStaticMarkup(
    <View
      data={data}
      api={vi.fn()}
      save={vi.fn()}
      setStudy={vi.fn()}
      canRun={false}
    />,
  );
  expect(html).toContain("Recording unavailable");
  expect(html).not.toContain("Failures to investigate");
  for (const replacement of [
    { ...removed, round: 1 },
    { ...removed, arm: "falsify" },
    { ...removed, id: "other" },
    { ...removed, arm: "other" },
    { ...removed, round: 3 },
  ]) {
    expect(
      failures.safeParse({
        study: { ...data.study, rows: [...rows, replacement] },
      }).success,
    ).toBe(false);
  }
  rows.push(removed);
  expect(failures.safeParse(data).success).toBe(true);
  rows.push(removed);
  expect(failures.safeParse(data).success).toBe(false);
});

test("failure queues reject missing or unrelated case, split and round references", () => {
  const data = failures.parse(fixture("failures"));
  const { fresh, familiar } = data.study.splits;
  const entry = fresh?.queue.find((q) => q.id === "B2");
  const otherSplit = familiar?.queue[0];
  if (!fresh || !entry || !otherSplit) throw Error("Missing queue controls");
  for (const invalid of [
    { ...entry, rounds: { ordinary: [], falsify: [] } },
    { ...entry, id: "absent" },
    otherSplit,
    { ...entry, issue: "Wrong source" },
    { ...entry, rounds: { ordinary: [1], falsify: [] } },
    { ...entry, rounds: { ordinary: [], falsify: [2] } },
    { ...entry, rounds: { ordinary: [], falsify: [1, 1] } },
  ]) {
    const queue = fresh.queue.map((q) => (q === entry ? invalid : q));
    const splits = { ...data.study.splits, fresh: { ...fresh, queue } };
    expect(
      failures.safeParse({ study: { ...data.study, splits } }).success,
      JSON.stringify(invalid),
    ).toBe(false);
  }
});

test("the failure viewer follows a single-method queue item and blocks an empty one", async () => {
  const data = failures.parse(fixture("failures"));
  const View = recordings.get("failures");
  if (!View) throw Error("Missing failure viewer");
  const props = {
    api: vi.fn(),
    save: vi.fn(),
    setStudy: vi.fn(),
    canRun: false,
  };
  const { rerender } = render(<View data={data} {...props} />);
  const user = userEvent.setup();
  await user.click(screen.getByRole("button", { name: "Run 2" }));
  await user.click(
    screen.getByRole("button", { name: /B2 · Unnecessary lookup/ }),
  );
  expect(
    screen.getByRole("button", { name: "Run 1" }).getAttribute("aria-pressed"),
  ).toBe("true");
  const entry = data.study.splits.fresh?.queue.find((q) => q.id === "B2");
  if (!entry) throw Error("Missing queue item");
  entry.rounds = { ordinary: [], falsify: [] };
  rerender(<View data={data} {...props} />);
  expect(screen.getByRole("alert").textContent).toContain(
    "Recording unavailable",
  );
  expect(screen.queryByRole("button")).toBeNull();
});
