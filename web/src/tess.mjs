// Four contours in the original 48-unit publication mark, outside first.
// Each pose is [half side, corner radius, angle, vertical scale, x, y].
export const rest = [9, 7, 5, 3].map((radius, i) => [
  20 - i * 5,
  radius,
  8 * i,
  1,
  0,
  0,
]);
export const period = {
  ready: 6000,
  thinking: 3600,
  searching: 5600,
  reply: 1600,
};

const mix = (a, b, t) => a + (b - a) * t;
const wave = (t) => (1 - Math.cos(2 * Math.PI * t)) / 2;
const pulse = (t) => wave(Math.min(1, Math.max(0, t)));

export function between(a, b, t) {
  return a.map((layer, i) => layer.map((n, j) => mix(n, b[i][j], t)));
}

const ease = (t) => (1 - Math.cos(Math.PI * Math.min(1, Math.max(0, t)))) / 2;

// Keep the same contours. The inside opens first. On the way back the
// outside recovers its corners first, closing around the smaller rings.
export function searchPose(ms, finishedAt = Infinity) {
  const exit = Math.max(1450, finishedAt);
  if (ms <= 0 || ms >= exit + 1100) return rest;
  const scan = ease((ms - 650) / 550) * (1 - ease((ms - exit) / 550));
  const a = (2 * Math.PI * (ms - 850)) / 3200;
  return rest.map(([r, corner, angle], i) => {
    const open = ease((ms - (3 - i) * 100) / 800);
    const close = ease((ms - exit - i * 100) / 800);
    const round = open - close;
    return [
      r,
      mix(corner, r, round),
      angle + (6 + i * 3) * Math.sin(Math.PI * round),
      1 - 0.08 * wave(a / (2 * Math.PI)) * scan,
      1.65 * i * Math.sin(a) * scan,
      0.87 * i * Math.cos(2 * a) * scan,
    ];
  });
}

export function pose(phase, elapsed) {
  if (phase === "searching")
    return searchPose((elapsed % period.searching) - 300, 4000);
  const t = (elapsed % period[phase]) / period[phase];
  return rest.map(([r, corner, angle], i) => {
    if (phase === "thinking") {
      // Tip the shared plane, lift each sheet and fold back inside out.
      const fold = wave(t);
      const lift = pulse((t - 0.035 * (3 - i)) / 0.895);
      return [
        mix(r, 15, fold),
        mix(corner, 4, fold),
        mix(angle, 45, fold),
        mix(1, 0.39, fold),
        0,
        (1.5 - i) * 7.8 * lift,
      ];
    }
    if (phase === "reply") {
      // Release one ripple from the centre, then lock back into the mark.
      const release = pulse((t - (3 - i) * 0.1) / 0.58);
      return [
        r - 1.7 * release,
        Math.min(r - 1.7 * release, corner + 0.9 * release),
        angle + 38 * release,
        1,
        0,
        0,
      ];
    }
    return [r, corner, angle + i * 2 * wave(t), 1, 0, 0];
  });
}

export function rectangle([r, corner, angle, height, x, y]) {
  return {
    x: -r,
    y: -r,
    width: 2 * r,
    height: 2 * r,
    rx: corner,
    transform: `translate(${24 + x} ${24 + y}) scale(1 ${height}) rotate(${angle})`,
  };
}
