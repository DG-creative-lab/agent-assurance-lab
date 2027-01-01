import { present, entries } from "./features/lab/schema";
type Study = Recording["study"];
import type { Recording } from "./features/lab/formation";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

const arms = {
  offline: "Offline checks",
  simple: "Terra · short prompt",
  skill: "Terra · review skill",
};
const labels: Record<string, string> = {
  "01": "Different SKU",
  "02": "Duplicate report",
  "03": "Second handoff",
  "04": "Corrected selection",
  "05": "Probe and shopper",
  "06": "Different sellers",
  "07": "Later store visit",
  "08": "Higher price",
  "09": "Repeated price gap",
  10: "Instruction in question",
  11: "Missing corrected SKU",
  12: "Repeated question",
};
const routes: Record<string, string> = {
  skip: "Skip",
  case: "Single incident",
  pattern: "Possible pattern",
  challenge: "Challenge earlier finding",
};

function Observation({
  name,
  row,
}: {
  name: string;
  row?: Study["cases"][number]["snapshot"]["event"] | null;
}) {
  if (!row) return null;
  return (
    <div>
      <b>
        {name} · {row.captured}
      </b>
      <p>{row.question}</p>
      <p>
        {row.origin.replaceAll("_", " ")} · {row.market} · {row.surface} ·{" "}
        {row.target} · {row.seller}
      </p>
      <p>
        Intended {row.expected_sku} · Selected {row.selected_sku || "unknown"}
        <br />
        Quoted £{row.quoted} · Store £{row.landed} on {row.landing_date}
      </p>
    </div>
  );
}

export default function FormationLab({
  study,
  setStudy,
}: Recording & Controls) {
  const [selected, pick] = useState("05");
  const item = present(study.cases.find((row) => row.id === selected));
  const { event, earlier, replaces } = item.snapshot;
  const disagrees = (id: string) =>
    entries(arms).some(([arm]) => study.routes[arm][id] !== study.labels[id]);
  return (
    <>
      <h1>When does an incident become a pattern?</h1>
      <p>
        Both Terra prompts surfaced every flagged handoff. Both also grouped
        three incidents too broadly under the project’s provisional rules. The
        review skill raised one extra alert for a copy.
      </p>
      <div className="evSteps">
        {entries(arms).map(([key, name]) => {
          const score = study.scores[key];
          return (
            <div key={key}>
              <b>
                {name} · {score.exact}/12 decisions matched
              </b>
              <p>
                {score.reviews} alerts · {score.missed.length} missed ·{" "}
                {score.false_alerts.length} unnecessary
              </p>
              <p>
                {score.calls
                  ? score.calls +
                    " calls · " +
                    score.tokens.toLocaleString("en-GB") +
                    " tokens · p95 " +
                    (present(score.p95_ms) / 1000).toFixed(2) +
                    " s"
                  : "No provider calls"}
              </p>
            </div>
          );
        })}
      </div>
      <div className="evNext">
        <b>Follow-up · Two more readings and blind review</b>
        <p>
          Both reviewers counted the same question on another day as evidence of
          repetition. They disagreed on mixing research probes and shopper
          incidents.
        </p>
        <button className="evBack" onClick={() => setStudy("generalisation")}>
          Compare independent findings
        </button>
      </div>
      <h2>Inspect a decision</h2>
      <div className="evGrid">
        <div className="evChoices">
          {study.cases.map(({ id }) => (
            <button
              key={id}
              aria-pressed={selected === id}
              onClick={() => pick(id)}
            >
              <strong>{labels[id]}</strong>
              <small>
                Case {id} · {disagrees(id) ? "Review difference" : "Agreed"}
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail" key={selected}>
          <div className="evMeta">
            Reference · {routes[present(study.labels[selected])]}
          </div>
          <h2>{labels[selected]}</h2>
          <div className="evSteps">
            <Observation name="Earlier" row={earlier.a} />
            <Observation name="Replaced" row={replaces} />
            <Observation name="New" row={event} />
            {entries(arms).map(([key, name]) => {
              const result = item[key];
              return (
                <div key={key}>
                  <b>
                    {name} · {routes[result?.route] || "Read failed"}
                  </b>
                  <p>{result?.reason}</p>
                  {result?.challenge && (
                    <details>
                      <summary>What could overturn it?</summary>
                      <p>{result.challenge}</p>
                    </details>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>
      <details>
        <summary>Scope and limits · No release</summary>
        <p>
          One fictional product family. The test author set the labels and wrote
          the offline checks. The model saw the observations and a short task
          without the labels or the exact grouping criteria. Each condition ran
          once per example. The slowest call gives p95 here.
        </p>
        <p>
          The project pilot requires a shared seller, origin, target, market,
          surface, currency and SKU comparison, with different questions on
          different dates. A pattern is a reason to investigate. These examples
          cannot establish shopper impact or generalisation.
        </p>
      </details>
    </>
  );
}
