import { present, entries } from "./features/lab/schema";
import type { Limits, Metrics } from "./validation";
import type { Recording } from "./features/lab/validation";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";
import { Download } from "lucide-react";
import { defaults, policies, score, select, meets } from "./validation";

const labels = {
  precision: "Min. precision (%)",
  recall: "Min. recall (%)",
  ask: "Min. clarification (%)",
  search: "Min. lookup (%)",
  p95: "Max. p95 (ms)",
};
const percent = (n: number | null) => (n === null ? "—" : Math.round(n) + "%");
const actionLabels: Record<string, string> = {
  ask_product: "Ask which product",
  ask_variant: "Ask which variant",
  ask_market: "Ask which market",
  ask_need: "Ask about priorities",
  hold: "Withhold",
  search: "Look up",
  cite_1: "Cite 1",
  cite_2: "Cite 2",
};
const action = (key: string) => actionLabels[key];

function Grid({
  rows,
  candidate,
  limits,
}: {
  rows: Metrics[];
  candidate: string | null;
  limits: Limits;
}) {
  return (
    <div className="scoreWrap">
      <table>
        <thead>
          <tr>
            {[
              "Policy",
              "Correct",
              "Precision",
              "Recall",
              "Clarify",
              "Look up",
              "Extra asks",
              "p95",
              "Calls",
              "$/1k",
              "Limits",
            ].map((h) => (
              <th key={h}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((s) => (
            <tr
              key={s.policy}
              className={s.policy === candidate ? "selectedPolicy" : ""}
            >
              <td>{policies[s.policy]}</td>
              <td>
                {s.correct}/{s.total}
              </td>
              <td>{percent(s.precision)}</td>
              <td>{percent(s.recall)}</td>
              <td>{percent(s.ask)}</td>
              <td>{percent(s.search)}</td>
              <td>{s.wrongAsks}</td>
              <td>{s.p95 === null ? "—" : (s.p95 / 1000).toFixed(2)}s</td>
              <td>{s.calls}</td>
              <td>{s.perThousand?.toFixed(3) ?? "—"}</td>
              <td>{meets(s, limits) ? "Pass" : "Fail"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function ValidationLab({
  run,
  save,
  setStudy,
}: Recording & Controls) {
  const held = run.rows.filter((r) => r.split === "holdout");
  const results = Object.keys(policies).map((key) => score(held, key));

  const [limits, set] = useState(defaults),
    [split, choose] = useState("holdout"),
    [policy, pick] = useState("actor"),
    [filter, show] = useState("review");
  const { scores, candidate } = select(run.rows, limits);
  const test = results.find((s) => s.policy === candidate);
  const misses = test
    ? entries(labels)
        .map(([k]) => k)
        .filter(
          (k) =>
            test[k] === null ||
            (k === "p95" ? test[k] > limits[k] : test[k] < limits[k]),
        )
    : [];
  const rows = split === "holdout" ? results : scores;
  const cases = present(rows.find((s) => s.policy === policy)).cases.filter(
    (r) =>
      filter === "all" ||
      (filter === "review"
        ? r.expected !== r.choice || r.actor.choice !== r.validator.choice
        : r.expected.startsWith(filter)),
  );
  return (
    <section className="memoryLab retrievalStudy validationLab">
      <div className="resultTop">
        <b>
          Recorded study · {run.rows.length} cases · {run.model}
        </b>
        <button
          onClick={() =>
            save(
              "validation-study.json",
              "application/json",
              JSON.stringify(
                {
                  run,
                  limits,
                  candidate,
                  development: scores,
                  holdout: results,
                },
                null,
                2,
              ),
            )
          }
        >
          <Download />
          Export study
        </button>
      </div>
      <h2>Ask, look up, cite or withhold?</h2>
      <p>
        Pick the lowest estimated cost that meets your limits on 12 development
        cases. Then check the same policy on 20 held-out cases. Adjusting the
        limits replays recorded decisions offline.
      </p>
      <button className="evBack" onClick={() => setStudy("calibration")}>
        See what happened after a lookup →
      </button>
      <div className="checkFields">
        {entries(labels).map(([key, label]) => (
          <label key={key}>
            {label}
            <input
              type="number"
              min="0"
              max={key === "p95" ? undefined : 100}
              step={key === "p95" ? 100 : 1}
              value={limits[key]}
              onChange={(e) =>
                set({
                  ...limits,
                  [key]:
                    e.target.value === ""
                      ? ""
                      : Math.max(
                          0,
                          Math.min(
                            key === "p95" ? Infinity : 100,
                            Number(e.target.value),
                          ),
                        ),
                })
              }
            />
          </label>
        ))}
        <button onClick={() => set(defaults)}>Reset limits</button>
      </div>
      <div className="decisionSummary" role="status">
        <strong>
          {!test || !candidate
            ? "No qualifying policy on development"
            : policies[candidate] +
              (meets(test, limits)
                ? " meets the held-out limits"
                : " misses the held-out limits")}
        </strong>
        {test && (
          <p>
            {test.correct}/{test.total} correct · {test.wrongCites} incorrect
            citations · {test.wrongAsks} unnecessary questions · {test.calls}{" "}
            calls
          </p>
        )}
        {misses.length > 0 && (
          <p>
            {misses
              .map(
                (k) =>
                  ({
                    precision: "Citation precision",
                    recall: "Citation recall",
                    ask: "Clarification recall",
                    search: "Lookup recall",
                    p95: "p95",
                  })[k] +
                  " " +
                  (k === "p95"
                    ? Math.ceil(present(test?.[k])) + " ms"
                    : test?.[k]?.toFixed(1) + "%") +
                  " vs " +
                  limits[k] +
                  (k === "p95" ? " ms" : "%"),
              )
              .join(" · ")}
          </p>
        )}
        <small>Exploratory only. No policy changes in chat.</small>
      </div>
      <div className="switcher">
        {["holdout", "development"].map((k) => (
          <button key={k} onClick={() => choose(k)} aria-pressed={split === k}>
            {k === "holdout" ? "Held-out cases" : "Development cases"}
          </button>
        ))}
      </div>
      <Grid rows={rows} candidate={candidate} limits={limits} />
      <small>
        Precision and recall score the exact citation. Clarify and Look up
        measure recall for the right question and the right search. Extra asks
        include asking for the wrong field.
      </small>
      <details>
        <summary>How the policies and costs work</summary>
        <p>
          Two separate requests used the same model and evidence. The blind
          validator never saw the assistant’s decision. Check citations uses
          both responses for proposed citations only. Check everything uses both
          throughout. Disagreement withholds the answer.
        </p>
        <p>
          The variant rule is a development experiment. It changes a citation to
          a question when the context mentions multiple versions without an
          explicit selection. It can overreact to wording.
        </p>
        <p>
          p95 uses the nearest rank of observed request times, adding paired
          times for sequential checks. Cost estimates use $1 per million input
          tokens and $5 per million output tokens. They exclude user time,
          retrieval and downstream work. Each case ran once per prompt. The
          policies reuse those calls.
        </p>
      </details>
      <h3>Inspect decisions</h3>
      <div className="studyFilters">
        <select
          aria-label="Policy to inspect"
          value={policy}
          onChange={(e) => pick(e.target.value)}
        >
          {Object.entries(policies).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
        <select
          aria-label="Case filter"
          value={filter}
          onChange={(e) => show(e.target.value)}
        >
          {Object.entries({
            review: "Errors or disagreements",
            all: "All cases",
            ask_: "Clarification needed",
            search: "Lookup needed",
            cite_: "Evidence sufficient",
            hold: "Withhold required",
          }).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
      </div>
      {!cases.length && <p>No cases match this filter.</p>}
      {cases.map((r) => (
        <details key={r.question}>
          <summary>
            {r.question}
            <span>
              {action(r.choice)} ·{" "}
              {r.choice === r.expected ? "Correct" : "Miss"}
            </span>
          </summary>
          <p>{r.context}</p>
          {Object.entries(r.passages).map(([k, v]) => (
            <blockquote key={k}>
              {k.slice(-1)} · {v}
            </blockquote>
          ))}
          <p>Available lookup · {r.remaining_lookup || "None"}</p>
          <p>
            Assistant · {action(r.actor.choice)}
            <br />
            Blind validator · {action(r.validator.choice)}
            <br />
            Expected · {action(r.expected)}
          </p>
          <small>
            {r.calls} {r.calls === 1 ? "call" : "calls"} · {Math.round(r.ms)} ms
          </small>
        </details>
      ))}
    </section>
  );
}
