import type { LabApi } from "./features/lab/viewer";
import { present } from "./features/lab/schema";
import * as z from "zod/mini";
import { validate } from "./shared/api";
import { simulation, type SimulationResult } from "./features/lab/simulations";
import type { save as download } from "./shared/format";
type Outcome = SimulationResult["trials"][number]["results"]["Index"];
type Cell = [string, (t: Outcome) => string];
import React, { useEffect, useState } from "react";
import { Download } from "lucide-react";

const routes = ["Index", "Specialist", "Adaptive"] as const;
const join = (items: string[]) => items.join(" · ") || "None";
const hours = (n: number | null) => (n == null ? "—" : n + " h");

function Trace({
  report,
  index,
  setIndex,
}: {
  report: SimulationResult;
  index: number;
  setIndex: (i: number) => void;
}) {
  const row = present(report.trials[index]);
  const cells: Cell[] = [
    [
      "Searches",
      (t) => t.calls.join(" → ") + (t.fallback ? " (fallback)" : ""),
    ],
    ["Accessible", (t) => join(t.accessible)],
    ["Found", (t) => join(t.found)],
    ["Supplied", (t) => join(t.supplied)],
    ["Evaluated", (t) => join(t.evaluated)],
    ["Retained", (t) => join(t.retained)],
    [
      "Decision",
      (t) => (t.choice ? t.choice + " · " + hours(t.hours) : t.outcome),
    ],
    ...(["access", "search", "context", "selection"] as const).map(
      (k): Cell => ["Loss at " + k, (t) => hours(t.losses[k])],
    ),
  ];
  return (
    <div className="trace">
      <h3>Follow one shopper</h3>
      <label>
        Market, spending limit and offer order
        <select value={index} onChange={(e) => setIndex(+e.target.value)}>
          {report.trials.map((t, i) => (
            <option key={i} value={i}>
              {t.market} · £{t.budget} · Order {t.rotation + 1}{" "}
              {report.regressed.includes(i)
                ? "· Worse"
                : report.improved.includes(i)
                  ? "· Better"
                  : "· Unchanged"}
            </option>
          ))}
        </select>
      </label>
      <p>
        Affordable in the reference market · {join(row.results.Index.feasible)}.
        Best battery life · {hours(row.results.Index.best)}.
      </p>
      <div className="tableWrap">
        <table>
          <thead>
            <tr>
              <th>Stage</th>
              {routes.map((s) => (
                <th key={s}>{s}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {cells.map(([label, render]) => (
              <tr key={label}>
                <td>{label}</td>
                {routes.map((s) => (
                  <td key={s}>{render(row.results[s])}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Loss measures hours of battery life left behind at each stage. A dash
        means there was no feasible comparison. Equal outcomes can hide
        different paths.
      </p>
      <details>
        <summary>Reference market and training examples</summary>
        <p>
          {Object.entries(present(report.markets[row.market]))
            .map(([id, v]) => id + " · £" + v.price + " · " + v.hours + " h")
            .join(" / ")}
        </p>
        <p>
          Every source returns all listed IDs at the same cost.{" "}
          {Object.entries(report.sources)
            .map(([k, v]) => k + " · " + v)
            .join(" / ")}
          .
        </p>
        <p>
          On the development catalogue, choose the budget threshold that gives
          the most total battery hours. Break ties by using the specialist less
          often. Freeze this before testing.
        </p>
        <table>
          <thead>
            <tr>
              <th>Training limit</th>
              <th>Index</th>
              <th>Specialist</th>
            </tr>
          </thead>
          <tbody>
            {report.training.map((t) => (
              <tr key={t.budget}>
                <td>£{t.budget}</td>
                <td>{hours(t.Index)}</td>
                <td>{hours(t.Specialist)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}

export default function Consideration({
  api,
  save,
}: {
  api: LabApi;
  save: typeof download;
}) {
  const [verified, verify] = useState("");
  async function replay(event: React.ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    verify("Checking every assignment…");
    try {
      if (file.size > 1900000)
        throw Error("Choose a JSON export under 1.9 MB.");
      const json = await file.text();
      validate(simulation, JSON.parse(json));
      const restored = validate(simulation, await api("replay", json));
      change(restored.design);
      verify(
        "Replay matched every trial and result. File origin remains unverified.",
      );
    } catch (e) {
      verify(e instanceof Error ? e.message : "Replay unavailable");
    }
  }
  const [design, change] = useState({
    capacity: 5,
    specialist: true,
    selection: "longest",
  });
  const [report, setReport] = useState<SimulationResult | null>(null),
    [snapshot, setSnapshot] = useState(""),
    [index, setIndex] = useState(0),
    [error, setError] = useState("");
  useEffect(() => {
    let current = true;
    setError("");
    api("study", design)
      .then((data) => {
        const text = validate(z.string(), data);
        const r = validate(simulation, JSON.parse(text));
        if (current) {
          setIndex(r.regressed[0] ?? r.improved[0] ?? 0);
          setSnapshot(text);
          setReport(r);
        }
      })
      .catch((e) => {
        if (current) setError(e.message);
      });
    return () => {
      current = false;
    };
  }, [design, api]);
  if (error) return <p role="alert">{error}</p>;
  if (!report) return <p>Comparing search routes…</p>;
  const wins = report.improved.length,
    harms = report.regressed.length,
    n = report.trials.length;
  function reset(update: Partial<typeof design>) {
    verify("");
    setReport(null);
    change({ ...design, ...update });
  }
  return (
    <div className="study">
      <div className="studyControls">
        <label>
          Specialist access
          <select
            value={String(design.specialist)}
            onChange={(e) => reset({ specialist: e.target.value === "true" })}
          >
            <option value="true">Allowed</option>
            <option value="false">Denied · use index</option>
          </select>
        </label>
        <label>
          Offers supplied
          <select
            value={design.capacity}
            onChange={(e) => reset({ capacity: +e.target.value })}
          >
            {[2, 3, 4, 5].map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </label>
        <label>
          Selection rule
          <select
            value={design.selection}
            onChange={(e) => reset({ selection: e.target.value })}
          >
            <option value="longest">Longest battery life</option>
            <option value="first">First affordable</option>
          </select>
        </label>
      </div>
      <h2>{report.decision}</h2>
      <p>
        Each route searches the marketplace first. A rule learned from five
        examples switches from the index to the specialist at £{report.cutoff}.
        Compare it with always using the index.
      </p>
      <div className="outcomeBar" aria-hidden="true">
        <div style={{ width: (wins / n) * 100 + "%" }} />
        <div style={{ width: ((n - harms - wins) / n) * 100 + "%" }} />
        <div style={{ width: (harms / n) * 100 + "%" }} />
      </div>
      <div className="outcomes">
        <span>{wins} better</span>
        <span>{n - wins - harms} unchanged</span>
        <span>{harms} worse</span>
      </div>
      <p>
        {n} matched comparisons across two new catalogues, eight budgets and
        five orderings. Reordering a mission does not create a new shopper.
      </p>
      <div className="tableWrap">
        <table>
          <thead>
            <tr>
              <th>Route</th>
              <th>Selected</th>
              <th>Mean loss</th>
              <th>Missed</th>
              <th>Correct pass</th>
              <th>Fallback</th>
            </tr>
          </thead>
          <tbody>
            {routes.map((k) => {
              const t = report.summary[k];
              return (
                <tr key={k}>
                  <td>{k}</td>
                  <td>
                    {t.eligible}/{t.assigned}
                  </td>
                  <td>{hours(t.mean_loss)}</td>
                  <td>{t.missed}</td>
                  <td>{t.abstained}</td>
                  <td>{t.fallback}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <small>
        Mean loss uses selections only. A miss skips an affordable offer. A
        correct pass means nothing was affordable. Any worse outcome blocks a
        general switch.
      </small>
      <Trace report={report} index={index} setIndex={setIndex} />
      <button
        className="bare"
        onClick={() =>
          save("synthetic-consideration-v1.json", "application/json", snapshot)
        }
      >
        <Download /> Export protocol and trials
      </button>
      <label className="upload">
        Replay file
        <input type="file" accept=".json" onChange={replay} />
      </label>
      <p role="status">{verified}</p>
    </div>
  );
}
