// @vitest-environment node
import { test, expect } from "vitest";
import { execFileSync } from "node:child_process";
import { stateSchema } from "../src/app/contracts";
import { memory, evidencePreview } from "../src/features/evidence/contracts";

test("offline multi-source checks and feedback retain the original evidence order", () => {
  const raw = execFileSync(
    "python3",
    [
      "-B",
      "-c",
      `
import json
from tests.test_sufficiency import ProjectInvestigationTests
from tests.test_validation_memory import MemoryLoopTests
from tests.test_independent_reader import IndependentReaderTests
for t in (ProjectInvestigationTests(), MemoryLoopTests(), IndependentReaderTests()):
    t.setUp()
    try:
        if isinstance(t,ProjectInvestigationTests):
            plan=t.preview("literal")
            print(json.dumps(plan))
            print(json.dumps(t.approve(plan)["state"]))
            t.post.assert_not_called()
        elif isinstance(t,MemoryLoopTests):
            case=t.save()
            t.note(case,"hold")
            print(json.dumps(t.state()))
            print(json.dumps(t.call("validation-memory")))
        else:
            t.review("supports")
            t.run_check("literal")
            print(json.dumps(t.state()))
    finally:
        t.doCleanups()
`,
    ],
    { cwd: "..", encoding: "utf8" },
  )
    .trim()
    .split("\n")
    .map((line): unknown => JSON.parse(line));
  const preview = evidencePreview.parse(raw[0]),
    state = stateSchema.parse(raw[1]),
    run = state.evidence_runs?.[0];
  expect(preview.sources).toHaveLength(2);
  expect(run?.steps?.map((s) => s.file)).toEqual(
    preview.sources.map((s) => s.file),
  );
  expect(
    stateSchema.safeParse({
      ...state,
      evidence_runs: [{ ...run, steps: run?.steps?.slice().reverse() }],
    }).success,
  ).toBe(false);
  const saved = stateSchema.parse(raw[2]),
    replay = memory.parse(raw[3]);
  expect(Object.keys(replay.statuses)).toContain(
    saved.validation_notes?.[0]?.case,
  );
  const reading = stateSchema.parse(raw[4]);
  expect(reading.citation_reviews?.[0]?.quote).toBeTruthy();
  expect(reading.citation_checks?.[0]?.assessment).toBeTruthy();
  expect(
    stateSchema.safeParse({
      ...reading,
      citation_checks: [{ ...reading.citation_checks?.[0], assessment: null }],
    }).success,
  ).toBe(false);
});
