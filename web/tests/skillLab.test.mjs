import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import test from "node:test";
import { transformSync } from "esbuild";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

// Render the actual component with the same JSX transform as the workspace.
const jsx = registerHooks({
  load(url, context, next) {
    if (!url.endsWith(".jsx")) return next(url, context);
    const { code } = transformSync(readFileSync(new URL(url)), { loader: "jsx" });
    return { format: "module", source: code, shortCircuit: true };
  },
});
const { default: SkillLab } = await import("../src/SkillLab.jsx");
jsx.deregister();

const recording = () =>
  JSON.parse(readFileSync(new URL("../src/skill-run.json", import.meta.url)));
const render = (study, studyId = "verified-test-run") =>
  renderToStaticMarkup(createElement(SkillLab, { study, studyId }));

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
