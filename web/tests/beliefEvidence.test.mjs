import test from "node:test";
import assert from "node:assert/strict";
import { initialEvidence } from "../src/beliefEvidence.mjs";

test("a replaced counter source needs a new passage but still challenges the belief", () => {
  const dock = { file: "dock", quote: "only decaf", role: "support" };
  const pier = { file: "pier", quote: "regular coffee", role: "counter" };
  const current = [{ file: "dock" }, { file: "pier-new" }];
  assert.deepEqual(initialEvidence(current, [dock, pier]), [
    dock,
    { file: "", quote: "", role: "counter" },
  ]);
});

test("new beliefs and drafts without facts start with a supporting passage", () => {
  const blank = [{ file: "", quote: "", role: "support" }];
  assert.deepEqual(initialEvidence([]), blank);
  assert.deepEqual(initialEvidence([], []), blank);
});
