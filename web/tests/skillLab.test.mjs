import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import test from "node:test";
import { transformSync } from "esbuild";
import React, { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

// Render the actual component with the same JSX transform as the workspace.
const jsx = registerHooks({
  load(url, context, next) {
    if (!url.endsWith(".jsx")) return next(url, context);
    const { code } = transformSync(readFileSync(new URL(url)), {
      loader: "jsx",
    });
    return { format: "module", source: code, shortCircuit: true };
  },
});
const { default: SkillLab } = await import("../src/SkillLab.jsx");
jsx.deregister();

const recording = () =>
  JSON.parse(readFileSync(new URL("../src/skill-run.json", import.meta.url)));
const render = (study, studyId = "verified-test-run") =>
  renderToStaticMarkup(
    createElement(SkillLab, { studyJson: JSON.stringify(study), studyId }),
  );

test("The export button downloads the exact snapshot accepted by published replay", async (t) => {
  const python = (source, input) =>
    execFileSync("python3", ["-B", "-c", source], {
      cwd: new URL("../../", import.meta.url),
      encoding: "utf8",
      input,
    });
  const response = JSON.parse(
    python(`
import json
from assurance_lab.bootstrap import study_recording
print(json.dumps(study_recording("skills")))
`),
  );
  let click;
  t.mock.method(React, "createElement", (type, props, ...children) => {
    if (type === "button" && children[0] === "Export study")
      click = props.onClick;
    return createElement(type, props, ...children);
  });
  const save = t.mock.fn();
  renderToStaticMarkup(createElement(SkillLab, { ...response, save }));
  click();
  assert.equal(save.mock.callCount(), 1);
  const [filename, type, content] = save.mock.calls[0].arguments;
  const download = await new Blob([content], { type }).text();
  assert.equal(type, "application/json");
  const id = python(
    `
import json, sys
from assurance_lab.bootstrap import passage_protocol
from assurance_lab.commerce.domain.reader_study import cases
from assurance_lab.commerce.domain.validator import judge
from assurance_lab.evaluation.adapters.archive import published_study_id
from assurance_lab.governance.application import replay_published
verified = replay_published(json.load(sys.stdin), cases(), passage_protocol(), judge,
                            study_id=published_study_id("skills"))
print(verified["study_id"])
`,
    download,
  ).trim();
  assert.equal(download, response.studyJson);
  assert.equal(id, response.studyId);
  assert.equal(filename, `passage-study-${id}.json`);
});

test("The held comparison explains the verified result and offers its export", () => {
  const study = recording();
  const html = render(study);
  assert.match(html, /Keep version 1\.0\.0/);
  assert.match(html, /GEPA 2 matched 12 of 12/);
  assert.match(html, /8\.3% more tokens/);
  assert.match(html, /no accuracy gain or material token saving/);
  assert.match(html, /Export study/);
  assert.doesNotMatch(html, /Eligible for review/);
});

test("Only explicit eligibility without blockers can recommend review", () => {
  const study = recording();
  const { gate } = study.report;
  for (const invalid of [
    null,
    { ...gate, status: "unknown", blockers: [] },
    { ...gate, status: "rejected", blockers: [] },
    { ...gate, status: "eligible for review" },
    { ...gate, blockers: [] },
    { ...gate, candidate: null },
    { ...gate, candidate: {}, status: "eligible for review", blockers: [] },
  ]) {
    study.report.gate = invalid;
    const html = render(study);
    assert.match(html, /unavailable/);
    assert.doesNotMatch(html, /review|Keep version|Export study/);
  }
  assert.match(render(recording(), null), /unavailable/);
  assert.match(render(null), /unavailable/);
});

test("Incomplete comparison data hides the recommendation and export", () => {
  for (const path of [
    "report.gate.candidate.p95_ms",
    "report.gate.candidate.supports.recall",
    "report.gate.baseline.contradicts.precision",
    "report.gate.candidate.coverage",
    "report.rows",
    "report.rows.0.input_tokens",
    "report.reflections",
    "report.winner",
    "report.binding",
    "report.binding.version",
    "report.started",
    "report.gepa_choice",
    "report.limits.mean_tokens",
    "report.development.manual.correct",
    "report.instructions.baseline",
    "report.digests.manual",
    "cases.development",
    "cases.holdout.0.input.passage",
  ]) {
    const study = recording();
    const keys = path.split(".");
    const field = keys.pop();
    delete keys.reduce((object, key) => object[key], study)[field];
    const html = render(study);
    assert.match(html, /unavailable/, path);
    assert.doesNotMatch(html, /review|Keep version|Export study|NaN/, path);
  }
  for (const studyJson of [undefined, "{", "null", "{}"]) {
    const html = renderToStaticMarkup(
      createElement(SkillLab, { studyJson, studyId: "verified-test-run" }),
    );
    assert.match(html, /unavailable/);
  }
});

test("A different comparison reports its own matches, token savings and development result", () => {
  const study = recording();
  const { gate } = study.report;
  gate.status = "eligible for review";
  gate.blockers = [];
  gate.baseline.correct = 11;
  gate.candidate.mean_tokens = gate.baseline.mean_tokens * 0.75;
  study.report.gepa_choice = "manual";
  const html = render(study);
  assert.match(html, /Eligible for review/);
  assert.match(html, /packaged reader matched 11 of 12/);
  assert.match(html, /25\.0% fewer tokens/);
  assert.match(html, /GEPA selected Hand-written/);
  assert.doesNotMatch(html, /Keep version|8\.3% more|Reasons for holding/);
});
