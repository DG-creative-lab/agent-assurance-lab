import { execFileSync } from "node:child_process";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import { recordings } from "../src/Study";
import { substitutions } from "../src/features/lab/substitutions";

test("a challenger that flags nothing still shows its 28 missed reviews", async () => {
  const data: unknown = JSON.parse(
    execFileSync(
      "python3",
      [
        "-B",
        "-c",
        `
import json
from tests.test_substitutions import Substitutions, study_recording
t = Substitutions()
t.setUp()
try:
    print(json.dumps(study_recording("substitutions", challenger=t.simulated())))
finally:
    t.doCleanups()
`,
      ],
      { cwd: "..", encoding: "utf8" },
    ),
  );
  const Viewer = recordings.get("substitutions");
  if (!Viewer) throw Error("Missing substitutions viewer");
  render(
    <Viewer
      data={data}
      api={vi.fn()}
      setStudy={vi.fn()}
      save={vi.fn()}
      canRun={false}
    />,
  );
  const user = userEvent.setup();
  await user.click(screen.getByRole("button", { name: "Model" }));
  await user.click(
    screen.getByRole("button", { name: /Read every case.*Short prompt/ }),
  );
  expect(screen.getByText("Missed reviews").textContent).toContain("0 → 28");
  expect(screen.getByText(/^Precision /).textContent).toMatch(
    /→ — · Recall .*→ 0%/,
  );

  const parsed = substitutions.parse(data);
  const comparison = parsed.study.comparisons.find((c) => c.after.review > 0);
  if (!comparison) throw Error("Missing positive review count");
  comparison.after.precision = null;
  expect(substitutions.safeParse(parsed).success).toBe(false);
});
