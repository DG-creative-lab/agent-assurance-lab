import test from "node:test";
import assert from "node:assert/strict";
import { firstChange } from "../src/sourceChange.mjs";

test("compare page text independently of headers and whitespace", () => {
  const before = { text: "Captured: Monday\r\n\r\nDecaf  in stock" };
  assert.equal(
    firstChange(before, { text: "Captured: Tuesday\n\nDecaf in stock" }),
    null,
  );
  assert.deepEqual(
    firstChange(before, { text: "Captured: Tuesday\n\nDecaf sold out" }),
    { earlier: "Decaf in stock", latest: "Decaf sold out" },
  );
});

test("keep added and removed final words visible in long passages", () => {
  const prefix = "Header\n\n" + "stock ".repeat(90);
  const a = { text: prefix },
    b = { text: prefix + "unavailable" };
  assert.match(firstChange(a, b).latest, /unavailable$/);
  assert.match(firstChange(b, a).earlier, /unavailable$/);
  assert.ok(firstChange(a, b).earlier.length < 100);
});
