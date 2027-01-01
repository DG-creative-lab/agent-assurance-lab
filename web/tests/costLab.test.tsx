import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { test, expect, vi } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import CostLab from "../src/CostLab";
import { cost } from "../src/features/lab/cost";

test("The original projection distinguishes measured and simulated usage", () => {
  const response = cost.parse(
    JSON.parse(
      execFileSync(
        "python3",
        [
          "-B",
          "-c",
          'import json; from assurance_lab.bootstrap import study_recording; print(json.dumps(study_recording("cost")))',
        ],
        { cwd: "..", encoding: "utf8", maxBuffer: 4 * 1024 * 1024 },
      ),
    ),
  );
  const html = renderToStaticMarkup(
    <CostLab
      {...response}
      setStudy={vi.fn()}
      api={vi.fn()}
      save={vi.fn()}
      canRun={false}
    />,
  );
  assert.match(html, /24 of 24 actions and verdicts matched/);
  assert.match(html, /measured 96 gpt-6.1-terra calls/);
  assert.match(html, /38,784 input tokens and 13,323 output tokens/);
  assert.match(html, /1 micro-USD per input token, 5 per output token/);
  assert.match(html, /10,000 per search/);
  assert.match(html, /Actual charges are unknown/);
  for (const key of ["projection", "assessment"] as const) {
    assert.ok(html.includes(response.study[key].id.slice(0, 12)));
  }
  response.study.assessment.projection_id = "other";
  expect(cost.safeParse(response).success).toBe(false);
});
