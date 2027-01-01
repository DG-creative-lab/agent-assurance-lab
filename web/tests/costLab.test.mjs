import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import test from "node:test";
import { transformSync } from "esbuild";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";

const jsx = registerHooks({
  load(url, context, next) {
    if (!url.endsWith(".jsx")) return next(url, context);
    const { code } = transformSync(readFileSync(new URL(url)), {
      loader: "jsx",
    });
    return { format: "module", source: code, shortCircuit: true };
  },
});
const { default: CostLab } = await import("../src/CostLab.jsx");
jsx.deregister();

test("The original projection distinguishes measured and simulated usage", () => {
  const response = JSON.parse(
    execFileSync(
      "python3",
      [
        "-B",
        "-c",
        'import json; from assurance_lab.bootstrap import study_recording; print(json.dumps(study_recording("cost")))',
      ],
      { cwd: new URL("../../", import.meta.url), maxBuffer: 4 * 1024 * 1024 },
    ),
  );
  const html = renderToStaticMarkup(createElement(CostLab, response));
  assert.match(html, /24 of 24 actions and verdicts matched/);
  assert.match(html, /measured 96 gpt-6.1-terra calls/);
  assert.match(html, /38,784 input tokens and 13,323 output tokens/);
  assert.match(html, /1 micro-USD per input token, 5 per output token/);
  assert.match(html, /10,000 per search/);
  assert.match(html, /Actual charges are unknown/);
  for (const key of ["projection", "assessment"]) {
    assert.ok(html.includes(response.study[key].id.slice(0, 12)));
  }
});
