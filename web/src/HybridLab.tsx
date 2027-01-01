import { present, entries } from "./features/lab/schema";
import type { Recording } from "./features/lab/sources";
type Hybrid = Recording["hybrid"];
type Item = Hybrid["analysis"]["cases"][number];
import { useState } from "react";
import { impactReasons, reviewPercent as percent } from "./sourceChange";

const names = {
  rules: "Rules",
  minimal: "Terra · short prompt",
  skill: "Terra · with skill",
  hybrid_minimal: "Hybrid · short prompt",
  hybrid_skill: "Hybrid · with skill",
};
const groups = {
  all: "All cases",
  prices: "Merchant prices",
  fictional: "Fictional cases",
  deferred: "Sent to Terra by hybrid",
};
const label = (value: string) => (value === "watch" ? "Watch" : "Review");

function CaseDetail({
  item,
  calls,
}: {
  item: Item;
  calls: Hybrid["report"]["calls"];
}) {
  return (
    <div className="evDetail">
      <div className="evMeta">
        {item.family} · Expected {label(item.expected)}
      </div>
      <h2>{item.input.claim}</h2>
      <p>
        <b>Revised note</b>
      </p>
      <p>{item.input.latest}</p>
      <div className="evSteps">
        <div>
          <b>Rules · {label(item.decisions.rules)}</b>
          <p>{impactReasons[item.rule]}</p>
        </div>
        {(["minimal", "skill"] as const).map((arm) => {
          const { result, ms } = present(
            calls.find((c) => c.id === item.id && c.arm === arm),
          );
          return (
            <div key={arm}>
              <b>
                {names[arm]} · {label(item.decisions[arm])}
              </b>
              <p>
                {result.verdict} · {ms.toLocaleString()} ms
              </p>
              {result.quote && <p>“{result.quote}”</p>}
            </div>
          );
        })}
      </div>
      <div className="evNext">
        <b>{item.deferred ? "Hybrid asks Terra" : "Hybrid keeps the rule"}</b>
        <p>
          Short prompt · {label(item.decisions.hybrid_minimal)}
          <br />
          With skill · {label(item.decisions.hybrid_skill)}
        </p>
      </div>
    </div>
  );
}

export default function HybridLab({ recording }: { recording: Hybrid }) {
  const {
    analysis: { cases, scores },
    report,
  } = recording;
  const [group, setGroup] = useState<keyof typeof groups>("all"),
    [id, pick] = useState<number | null>(null);
  const disagree = (c: Item) => new Set(Object.values(c.decisions)).size > 1;
  const rank = (c: Item) =>
    c.decisions.skill !== c.decisions.minimal ||
    c.decisions.hybrid_minimal !== c.decisions.minimal
      ? 2
      : Number(disagree(c));
  const alternative = scores.exploratory.without_value_shortcut;
  const rows = cases
    .filter(
      (c) =>
        group === "all" ||
        c.kind === group ||
        (group === "deferred" && c.deferred),
    )
    .sort((a, b) => rank(b) - rank(a));
  const selected = present(rows.find((c) => c.id === id) || rows[0]);
  return (
    <>
      <p>
        Would Tess make better review decisions with a skill? Each case was read
        twice by {report.binding.model}, once with a short prompt and once with{" "}
        {report.binding.skill} {report.binding.version} added. The hybrid reuses
        those reads when the earlier quote disappears or its context changes.
      </p>
      <div className="quality-tabs" role="group" aria-label="Case group">
        {entries(groups).map(([key, name]) => (
          <button
            key={key}
            aria-pressed={group === key}
            onClick={() => {
              setGroup(key);
              pick(null);
            }}
          >
            {name}
          </button>
        ))}
      </div>
      <div
        className="hybridResults"
        role="region"
        aria-label="Policy scores"
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              {[
                "Method",
                "Precision",
                "Recall",
                "False alerts",
                "Missed",
                "Calls",
                "Tokens",
                "p95 call",
              ].map((title) => (
                <th scope="col" key={title}>
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {entries(names).map(([arm, name]) => {
              const s = scores[group][arm];
              return (
                <tr key={arm}>
                  <th scope="row">{name}</th>
                  <td>{percent(s.precision)}</td>
                  <td>{percent(s.recall)}</td>
                  <td>{s.extra}</td>
                  <td>{s.missed}</td>
                  <td>{s.requests}</td>
                  <td>{(s.input_tokens + s.output_tokens).toLocaleString()}</td>
                  <td>
                    {s.p95_ms == null
                      ? "—"
                      : (s.p95_ms / 1000).toFixed(2) + " s"}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <p>
        {rows.length} cases · {rows.filter(disagree).length} priority
        disagreements shown first. Uncertain or failed reads stay in Review.
        Terra marked {scores[group].minimal.uncertain} uncertain with the short
        prompt and {scores[group].skill.uncertain} with the skill. Failed calls
        · {scores[group].minimal.failed + scores[group].skill.failed}
      </p>
      {group === "all" && (
        <details>
          <summary>What if Terra checked apparent price changes too?</summary>
          <p>
            In a follow-up replay, the short-prompt hybrid asked Terra about
            every apparent value change. That would take {alternative.requests}{" "}
            calls instead of {scores.all.hybrid_minimal.requests}, leaving{" "}
            {alternative.extra} false alerts and {alternative.missed} misses. We
            chose this test after inspecting the Glen torch example. It needs a
            fresh sample.
          </p>
        </details>
      )}
      <div className="evGrid">
        <div className="evChoices" aria-label="Claim changes">
          {rows.map((item) => (
            <button
              key={item.id}
              aria-pressed={selected.id === item.id}
              onClick={() => pick(item.id)}
            >
              <strong>{item.input.product}</strong>
              <small>
                {disagree(item) ? "Disagree" : "Agree"} · {item.family} ·{" "}
                {label(item.expected)} expected
              </small>
            </button>
          ))}
        </div>
        <CaseDetail item={selected} calls={report.calls} />
      </div>
    </>
  );
}
