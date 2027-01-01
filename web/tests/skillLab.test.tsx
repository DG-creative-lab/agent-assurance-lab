import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { test, vi } from "vitest";
import { Blob } from "node:buffer";
import { render as mount, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { renderToStaticMarkup } from "react-dom/server";
import SkillLab from "../src/SkillLab";
import { skills } from "../src/features/lab/viewer";
import { parseSkillStudy } from "../src/skillStudy";
const recording = () => {
  const study = parseSkillStudy(readFileSync("src/skill-run.json", "utf8"));
  assert.ok(study);
  return study;
};
const render = (study: unknown, studyId: string | null = "verified-test-run") =>
  renderToStaticMarkup(
    <SkillLab
      studyJson={JSON.stringify(study)}
      studyId={studyId}
      save={vi.fn()}
    />,
  );
test("The export button downloads the exact snapshot accepted by published replay", async () => {
  const python = (source: string, input?: string) =>
    execFileSync("python3", ["-B", "-c", source], {
      cwd: "..",
      encoding: "utf8",
      input,
    });
  const response = skills.parse(
    JSON.parse(
      python(`
import json
from assurance_lab.bootstrap import study_recording
print(json.dumps(study_recording("skills")))
`),
    ),
  );
  const save = vi.fn<(name: string, type: string, content: string) => void>();
  mount(<SkillLab {...response} save={save} />);
  await userEvent
    .setup()
    .click(screen.getByRole("button", { name: "Export study" }));
  assert.equal(save.mock.calls.length, 1);
  const first = save.mock.calls[0];
  assert.ok(first);
  const [filename, type, content] = first;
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
    Reflect.set(study.report, "gate", invalid);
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
    let object: unknown = study;
    for (const key of keys) {
      assert.ok(object && typeof object === "object");
      object = Reflect.get(object, key);
    }
    assert.ok(field && object && typeof object === "object");
    Reflect.deleteProperty(object, field);
    const html = render(study);
    assert.match(html, /unavailable/, path);
    assert.doesNotMatch(html, /review|Keep version|Export study|NaN/, path);
  }
  for (const studyJson of [undefined, "{", "null", "{}"]) {
    const html = renderToStaticMarkup(
      <SkillLab
        studyJson={studyJson}
        studyId="verified-test-run"
        save={vi.fn()}
      />,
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
