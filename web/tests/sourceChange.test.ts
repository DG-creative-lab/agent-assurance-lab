import { test } from "vitest";
import assert from "node:assert/strict";
import { firstChange, linkedClaim, reviewPercent } from "../src/sourceChange";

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
  assert.match(firstChange(a, b)?.latest ?? "", /unavailable$/);
  assert.match(firstChange(b, a)?.earlier ?? "", /unavailable$/);
  assert.ok((firstChange(a, b)?.earlier.length ?? Infinity) < 100);
});

test("show only the claim tied to the event, even after later reviews", () => {
  const review = {
    artefact: "case",
    file: "original",
    claim: "Original claim",
    quote: "Original passage",
    verdict: "supports",
  } as const;
  const state = {
    citation_reviews: [review, { ...review, verdict: "contradicts" as const }],
  };
  const link: Parameters<typeof linkedClaim>[2] = {
    ref: ["citation_reviews", 0],
    file: "original",
  };
  assert.equal(linkedClaim(state, "case", link)?.verdict, "supports");
  assert.equal(linkedClaim(state, "other", link), null);
  assert.equal(linkedClaim(state, "case", { ...link, file: "revision" }), null);
  assert.equal(
    linkedClaim(state, "case", { ...link, ref: ["citation_reviews", 2] }),
    null,
  );
});

test("display the recorded investigation step, not the first passage", () => {
  const state = {
    evidence_runs: [
      {
        artefact: "case",
        plan: { claim: "A", sources: [{ file: "first" }, { file: "second" }] },
        steps: [
          { assessment: { quote: "First", verdict: "supports" } },
          { assessment: { quote: "Second", verdict: "contradicts" } },
        ],
      },
    ],
  };
  const row = linkedClaim(state, "case", {
    ref: ["evidence_runs", 0, 1],
    file: "second",
  });
  assert.ok(row);
  assert.equal(row.quote, "Second");
  assert.equal(row.origin, "Investigation");
});

test("show the same rounded precision in benchmark and governance", () => {
  assert.equal(reviewPercent(0.9655), "96.6%");
  assert.equal(reviewPercent(1), "100%");
  assert.equal(reviewPercent(null), "—");
});
