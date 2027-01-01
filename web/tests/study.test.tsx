import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import Study from "../src/Study";

const item = {
  id: "reader",
  subject: "Evidence",
  origin: "Fixture",
  mode: "Recorded",
  operations: [],
};
const run = [
  {
    case: "a",
    claim: "First",
    expected: "supports",
    assessment: { verdict: "supports" },
  },
  {
    case: "b",
    claim: "Second",
    expected: "contradicts",
    assessment: { verdict: "insufficient" },
  },
];

function open(api: () => Promise<unknown>) {
  const setStudy = vi.fn();
  render(
    <Study
      item={item}
      api={api}
      save={vi.fn()}
      setStudy={setStudy}
      Simulation={() => null}
    />,
  );
  return setStudy;
}

test("loading a recording is read-only and the disagreement filter is local", async () => {
  const user = userEvent.setup();
  const api = vi.fn(async () => ({ run }));
  const navigate = open(api);
  expect(screen.getByRole("status").textContent).toMatch(/Loading/);
  await screen.findByText("First");
  await user.click(screen.getByRole("button", { name: /disagreements/ }));
  expect(screen.queryByText("First")).toBeNull();
  expect(screen.getByText("Second")).toBeTruthy();
  await user.click(screen.getByRole("button", { name: /Evaluations/ }));
  expect(navigate).toHaveBeenCalledWith("evaluations");
  expect(api.mock.calls).toEqual([["lab-recording", { study: "reader" }]]);
});

test("a denied read gives no verdict or download", async () => {
  open(async () => {
    throw new Error("Unavailable");
  });
  expect((await screen.findByRole("alert")).textContent).toBe("Unavailable");
  expect(screen.queryByRole("heading")).toBeNull();
  expect(screen.queryByRole("button", { name: /export/i })).toBeNull();
});
