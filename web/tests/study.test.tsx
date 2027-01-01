import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";
import Study from "../src/Study";

const item = {
  id: "reader",
  question: "Does the passage support the claim?",
  subject: "Evidence",
  origin: "Fixture",
  mode: "Recorded",
  operations: [],
};
const run = [
  {
    case: "a",
    elapsed_ms: 1,
    product: "Example",
    passage: "Passage A",
    literal: "supports",
    claim: "First",
    expected: "supports",
    assessment: { message: "Read", quote: "", verdict: "supports" },
  },
  {
    case: "b",
    elapsed_ms: 1,
    product: "Example",
    passage: "Passage B",
    literal: "insufficient",
    claim: "Second",
    expected: "contradicts",
    assessment: { message: "Read", quote: "", verdict: "insufficient" },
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

test.each([{ rows: run }, { run: [{ ...run[0], assessment: null }] }])(
  "incomplete reader recordings never show a verdict",
  async (data) => {
    const navigate = open(async () => data);
    await screen.findByRole("alert");
    expect(screen.queryByRole("heading")).toBeNull();
    await userEvent
      .setup()
      .click(screen.getByRole("button", { name: /Evaluations/ }));
    expect(navigate).toHaveBeenCalledWith("evaluations");
  },
);

test("a response delivered after leaving a study is ignored", async () => {
  let release: (v: unknown) => void = () => {};
  const api = vi.fn(
    () =>
      new Promise<unknown>((res) => {
        release = res;
      }),
  );
  const props = {
    api,
    save: vi.fn(),
    setStudy: vi.fn(),
    Simulation: () => null,
  };
  const { rerender } = render(<Study {...props} item={item} />);
  rerender(<Study {...props} item={{ ...item, id: "paired" }} />);
  release({ run });
  await screen.findByRole("button", { name: "Run simulation" });
  expect(screen.queryByText("First")).toBeNull();
  expect(api).toHaveBeenCalledTimes(1);
});

import { RecordingBoundary } from "../src/features/lab/viewer";
test("viewer errors leave navigation available", async () => {
  function Broken(): never {
    throw Error("invalid recording");
  }
  vi.spyOn(console, "error").mockImplementation(() => {});
  const back = vi.fn();
  render(
    <>
      <button onClick={back}>Evaluations</button>
      <RecordingBoundary>
        <Broken />
      </RecordingBoundary>
    </>,
  );
  expect(screen.getByRole("alert").textContent).toMatch(/unavailable/);
  await userEvent.setup().click(screen.getByRole("button"));
  expect(back).toHaveBeenCalledOnce();
});

import { PatternReview } from "../src/AuthorityLab";
test("a denied pattern review cannot display or activate a draft", async () => {
  const api = vi.fn(async () => {
    throw Error("Unavailable");
  });
  render(<PatternReview api={api} visit={vi.fn()} />);
  expect((await screen.findByRole("alert")).textContent).toBe("Unavailable");
  expect(api.mock.calls).toEqual([["lab-recording", { study: "authority" }]]);
  expect(screen.queryByRole("button")).toBeNull();
});
