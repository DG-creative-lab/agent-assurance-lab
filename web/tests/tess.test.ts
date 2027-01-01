import type { Phase } from "../src/tess";
const phases = (): Phase[] =>
  Object.keys(period).filter((name): name is Phase =>
    Object.hasOwn(period, name),
  );
import { test } from "vitest";
import assert from "node:assert/strict";
import { rest, pose, period, rectangle, searchPose } from "../src/tess";

test("The resting silhouette retains the four publication contours", () => {
  assert.deepEqual(rest, [
    [20, 9, 0, 1, 0, 0],
    [15, 7, 8, 1, 0, 0],
    [10, 5, 16, 1, 0, 0],
    [5, 3, 24, 1, 0, 0],
  ]);
  for (const phase of phases())
    assert.deepEqual(pose(phase, 0).map(rectangle), rest.map(rectangle));
});

for (const phase of phases()) {
  const duration = period[phase];
  test(phase + " closes continuously at the seam", () => {
    const start = pose(phase, 0);
    assert.deepEqual(pose(phase, duration), start);
    const b = pose(phase, duration - 1).flat(),
      a = pose(phase, 1).flat();
    start.flat().forEach((v, i) => {
      assert.ok(a[i] !== undefined && b[i] !== undefined);
      assert.ok(Math.abs(b[i] - v) < 0.05);
      assert.ok(Math.abs(a[i] + b[i] - 2 * v) < 0.002);
    });
  });
  test(phase + " keeps rounded contours and the stroke inside the icon", () => {
    for (let t = 0; t < duration; t += 10) {
      for (const [r, corner, angle, h, x, y] of pose(phase, t)) {
        const a = (angle * Math.PI) / 180;
        const extent =
          (r - corner) * (Math.abs(Math.cos(a)) + Math.abs(Math.sin(a))) +
          corner;
        assert.ok(r >= corner && corner > 0 && h > 0);
        assert.ok(Math.abs(x) + extent + 1.25 <= 24);
        assert.ok(Math.abs(y) + h * extent + 1.25 <= 24);
      }
    }
  });
}

test("Search rounds the inner square first, then recovers the outer corners first", () => {
  const entering = searchPose(200);
  assert.ok(entering[0] && rest[0] && entering[3] && rest[3]);
  assert.deepEqual(rectangle(entering[0]), rectangle(rest[0]));
  assert.ok(entering[3][1] > rest[3][1]);
  const returning = searchPose(1800, 1600);
  assert.ok(returning[0] && returning[3]);
  assert.ok(returning[0][1] < rest[0][0]);
  assert.equal(returning[3][1], rest[3][0]);
});

test("Instant and long searches both resolve continuously into the same mark", () => {
  for (const end of [0, 250, 900, 1450, 2450, 6700, 19830]) {
    assert.deepEqual(searchPose(end, end), searchPose(end));
    for (let t = 1100; t <= Math.max(1450, end); t += 100) {
      const rings = searchPose(t, end);
      rings.forEach(([r, corner], i) => {
        assert.equal(r, rest[i]?.[0]);
        assert.equal(corner, r);
      });
    }
    assert.deepEqual(searchPose(Math.max(1450, end) + 1100, end), rest);
  }
});
