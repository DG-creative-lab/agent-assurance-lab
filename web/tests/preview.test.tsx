import { execFileSync } from "node:child_process";
import { test, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Reader } from "../src/Reader";
import { Investigate } from "../src/Investigation";
import { request } from "../src/app/contracts";
import {
  readerPreview,
  evidencePreview,
  type PreviewProps,
} from "../src/features/evidence/contracts";

const [reader, multi, empty] = execFileSync(
  "python3",
  [
    "-B",
    "-c",
    `
import json
from tests.test_independent_reader import IndependentReaderTests, BASE
from tests.test_sufficiency import ProjectInvestigationTests
for t in (IndependentReaderTests(),ProjectInvestigationTests()):
    t.setUp()
    try:
        if isinstance(t,IndependentReaderTests):
            print(json.dumps(t.app(BASE+"plan-reader", {
                "revision": t.state()["revision"], "artefact":t.aid,
                "engine":"terra", "selection":t.selection,
            })))
        else:
            print(json.dumps(t.preview()))
            print(json.dumps(t.preview(product="")))
        t.post.assert_not_called()
    finally:
        t.doCleanups()
`,
  ],
  { cwd: "..", encoding: "utf8" },
)
  .trim()
  .split("\n")
  .map((line): unknown => JSON.parse(line));

const reading = readerPreview.parse(reader);
const investigation = evidencePreview.parse(multi);
test("only consistent billing terms permit approval", () => {
  for (const [schema, plan] of [
    [readerPreview, reading],
    [evidencePreview, investigation],
  ] as const) {
    for (const fields of [
      { model: null },
      { model: " " },
      { funding: "offline" },
      { funding: "unknown" },
      { engine: "other" },
      { engine: "literal" },
      { engine: "literal", model: null },
      { engine: "literal", funding: "offline" },
      { funding: "own_key", model: null },
    ])
      expect(schema.safeParse({ ...plan, ...fields }).success).toBe(false);
    expect(schema.safeParse({ ...plan, funding: "own_key" }).success).toBe(
      true,
    );
    expect(
      schema.safeParse({
        ...plan,
        engine: "literal",
        model: null,
        funding: "offline",
      }).success,
    ).toBe(true);
  }
  const local = evidencePreview.parse(empty);
  expect(local.sources).toHaveLength(0);
  expect(local.funding).toBe("offline");
  expect(
    evidencePreview.safeParse({
      ...local,
      model: investigation.model,
      funding: "personal",
    }).success,
  ).toBe(false);
});

test.each(["reader", "investigation"])(
  "a malformed %s preview cannot offer offline or billable approval",
  async (kind) => {
    const user = userEvent.setup();
    const single = kind === "reader";
    const plan = single ? reading : investigation;
    const fetch = vi.fn(async () => Response.json({ ...plan, model: null }));
    vi.stubGlobal("fetch", fetch);
    const change = vi.fn();
    const props: PreviewProps = {
      report: { key: "case" },
      revision: 1,
      change,
      api: (action, body) => request({ project: "Commerce" }, action, body),
    };
    if (single)
      render(
        <Reader
          {...props}
          selection={{
            claim: reading.claim,
            file: reading.file,
            citation: reading.citation,
          }}
        />,
      );
    else {
      render(
        <Investigate {...props} claim={plan.claim} suggested={plan.product} />,
      );
      await user.click(screen.getByText("Investigate across sources"));
    }
    const preview = screen.getByRole("button", { name: /Preview Terra/ });
    await user.click(preview);
    expect((await screen.findByRole("alert")).textContent).toMatch(
      /unavailable/,
    );
    expect(screen.queryByRole("button", { name: /^(Run|Approve)/ })).toBeNull();
    fetch.mockResolvedValueOnce(
      Response.json({
        ...plan,
        engine: "literal",
        funding: "offline",
        model: null,
      }),
    );
    await user.click(preview);
    expect((await screen.findByRole("alert")).textContent).toMatch(
      /different reader/,
    );
    expect(screen.queryByRole("button", { name: /^(Run|Approve)/ })).toBeNull();
    fetch.mockResolvedValueOnce(Response.json(plan));
    await user.click(preview);
    await screen.findByRole("button", { name: /Approve .*Terra/ });
    expect(screen.getByText(/billable OpenAI/)).toBeTruthy();
    expect(change).not.toHaveBeenCalled();
    expect(fetch).toHaveBeenCalledTimes(3);
  },
);
