import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "vitest";
import { defaults, meets, replay, score, select } from "../src/validation";
import { validation } from "../src/features/lab/validation";
const {
  run: { rows },
} = validation.parse({
  run: JSON.parse(readFileSync("src/validation-run.json", "utf8")),
});
const held = rows.filter((r) => r.split === "holdout");
const call = (choice: string, ms: number) => ({
  choice,
  requests: 1,
  ms,
  input_tokens: 100,
  output_tokens: 10,
});
const sample = (expected: string, actor: string, validator = actor) => ({
  question: "Example",
  split: "development",
  passages: {},
  remaining_lookup: null,
  expected,
  context: "",
  actor: call(actor, 50),
  validator: call(validator, 100),
});

test("A blind check can veto a citation but cannot replace the evidence", () => {
  const row = sample("cite_1", "cite_2", "cite_1");
  assert.deepEqual(replay(row, "selective"), {
    choice: "hold",
    ms: 150,
    cost: 300,
    calls: 2,
  });
  assert.deepEqual(
    replay(Object.assign({}, row, { expected: "hold" }), "selective"),
    replay(row, "selective"),
  );
  const ask = sample("ask_need", "ask_need", "search");
  assert.equal(replay(ask, "selective").calls, 1);
  assert.equal(replay(ask, "dual").choice, "hold");
});
test("Incorrect evidence and wrong clarification field each count as errors", () => {
  const data = [
    sample("ask_need", "ask_product"),
    sample("ask_market", "ask_market"),
    sample("search", "ask_need"),
    sample("cite_1", "cite_2"),
    sample("cite_2", "cite_2"),
  ];
  const s = score(data, "actor");
  assert.deepEqual(
    [s.correct, s.ask, s.search, s.wrongAsks, s.precision, s.recall],
    [2, 50, 0, 2, 50, 50],
  );
  const silent = score([sample("hold", "hold")], "actor");
  assert.equal(silent.precision, null);
  assert.equal(meets(silent, defaults), false);
});
test("Policy selection excludes holdout labels and fails closed for unattainable limits", () => {
  const winner = select(rows, defaults).candidate;
  assert.equal(winner, "scope");
  assert.equal(
    select(
      rows.filter((r) => r.split === "development"),
      defaults,
    ).candidate,
    winner,
  );
  assert.equal(select(rows, { ...defaults, p95: 100 }).candidate, null);
  // @ts-expect-error -- Exercise a cleared form field at runtime.
  assert.equal(select(rows, { ...defaults, precision: "" }).candidate, null);
  assert.equal(meets(score(held, winner), defaults), false);
});
test("Measured holdout latency uses nearest rank and serial checks only where invoked", () => {
  const actor = score(held, "actor"),
    selective = score(held, "selective"),
    dual = score(held, "dual");
  assert.equal(held.length, 20);
  assert.ok(
    selective.p95 !== null &&
      selective.perThousand !== null &&
      dual.perThousand !== null,
  );
  assert.deepEqual(
    [actor.correct, actor.calls, actor.p95, actor.wrongCites],
    [19, 20, 1431.13, 1],
  );
  assert.deepEqual(
    [
      selective.correct,
      selective.calls,
      Math.round(selective.p95),
      selective.wrongCites,
    ],
    [20, 27, 2900, 0],
  );
  assert.deepEqual([dual.correct, dual.calls], [20, 40]);
  assert.ok(selective.perThousand < dual.perThousand);
  assert.equal(
    rows.reduce((s, r) => s + r.actor.requests + r.validator.requests, 0),
    64,
  );
});
