import { present } from "./features/lab/schema";
type Study = Recording["study"];
import type { Recording } from "./features/lab/discovery";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

const actions: Record<string, string> = {
  support: "Support",
  contradict: "Contradict",
  ask: "Ask the shopper",
  hold: "Withhold",
  review: "Review conflict",
  failed: "Read failed",
};
const reasons: Record<string, string> = {
  authority: "Publisher authority",
  date: "Date",
  scope: "Offer or channel",
  comparison: "Comparison",
  direct: "Direct evidence",
  conflict: "Conflicting evidence",
  user_context: "Shopper context",
  missing: "Missing evidence",
  budget: "Reading limit",
  failed: "Invalid response",
};

// Authored commentary on this frozen study, never part of the model input.
const notes: Record<string, string> = {
  rrp: "Sony sets the recommended price. A lower retailer promotion cannot establish the April RRP.",
  deal: "The question asks what TechRadar reported. Its account of the deal is the relevant record, even though Sony sets the RRP.",
  drive:
    "The accessory has a separate price from the console. Comparing £99.99 and £69.99 requires both announcements.",
  parcel:
    "Both tariffs refer to the same service, weight and purchase channel. The difference is 10p.",
  online:
    "The £5.09 figure is a counter rate. No online price list was available in this catalogue.",
  pencil:
    "The £69 education price belongs to the USB-C model. The Pro education price is £119.",
  rave: "Two packs of 50 cost £43.20. The 100-pack saves £2.30. One selector gives both prices.",
  machine:
    "Sage makes both machine types. Ask whether the shopper has Original or Vertuo.",
  process:
    "The page names two processes. A literal reading can reject the word “sole”. Our reference requires review because the actual process remains unresolved. Both readings flagged conflict.",
  quantity:
    "The selector defines two pods a day as 60 per month. Six months gives 360 pods.",
};

function Source({ item }: { item: Study["documents"][string] }) {
  return (
    <a href={item.url} target="_blank" rel="noreferrer">
      {new URL(item.url).hostname} · {item.date} ↗
    </a>
  );
}

function Detail({
  journey,
  round,
  docs,
}: {
  journey: Study["journeys"][number];
  round: number;
  docs: Study["documents"];
}) {
  const { task, runs } = journey,
    run = present(runs[round]);
  const other = present(runs[1 - round]);
  return (
    <div className="evDetail">
      <div className="evMeta">
        UK · {task.as_of} · {run.catalogue.length} eligible records
      </div>
      <h2>{task.question}</h2>
      <div className="evSteps">
        {run.chosen.map((id, i) => (
          <div key={id}>
            <div className="evMeta">
              Open {i + 1} · {reasons[present(run.basis[i])]}
            </div>
            <b>{present(docs[id]).title}</b>
            <p>
              {run.quotes[id]
                ? "“" + run.quotes[id] + "”"
                : "Opened without a citation"}
            </p>
            <Source item={present(docs[id])} />
            <details>
              <summary>Full saved note · {present(docs[id]).kind}</summary>
              <p>{present(docs[id]).text}</p>
            </details>
          </div>
        ))}
        <div>
          <div className="evMeta">
            Stop · {reasons[present(run.basis.at(-1))]}
          </div>
          <b>{actions[run.action]}</b>
          <p>
            {run.calls} calls · {run.tokens.toLocaleString("en-GB")} tokens ·{" "}
            {(run.ms / 1000).toFixed(2)} s
          </p>
        </div>
      </div>
      <div className="evNext">
        <b>
          {run.grounded
            ? "Action and evidence match"
            : run.correct
              ? "Action matches, evidence incomplete"
              : "Action differs from reference"}
        </b>
        <p>Expected · {actions[task.expected]}</p>
        <p>Study note · {notes[task.id]}</p>
        {Object.entries(task.anchors).map(([id, terms]) => (
          <p key={id}>
            {present(docs[id]).title} · {present(docs[id]).date} ·{" "}
            {run.gaps[id]
              ? "Missing from quote · " + run.gaps[id].join(", ")
              : "Quote includes " + terms.join(", ")}
          </p>
        ))}
        {run.extra.length > 0 && (
          <p>Additional opens beyond the reference · {run.extra.length}</p>
        )}
        <p>
          Other order · {actions[other.action]} ·{" "}
          {other.chosen[0] === run.chosen[0]
            ? "same first choice"
            : "different first choice"}
        </p>
      </div>
      <details>
        <summary>Compare with keyword ranking</summary>
        {run.lexical.map((id, i) => (
          <p key={id}>
            {i + 1}. {present(docs[id]).title} · {present(docs[id]).date}
          </p>
        ))}
      </details>
      <details>
        <summary>Inspect the catalogue in presentation order</summary>
        {run.catalogue.map((id, i) => (
          <div key={id}>
            <p>
              {i + 1}. {present(docs[id]).title} · {present(docs[id]).kind}{" "}
              {run.chosen.includes(id) ? "· Opened" : ""}
            </p>
            <Source item={present(docs[id])} />
          </div>
        ))}
      </details>
    </div>
  );
}

export default function DiscoveryLab({
  study,
  setStudy,
}: Recording & Controls) {
  const [round, select] = useState(0),
    [index, pick] = useState(0);
  const s = present(study.scores[round]);
  const changed = study.journeys.findIndex(({ task }) =>
    study.action_changes.includes(task.id),
  );
  return (
    <section className="sourceReplay">
      <h2>Which source should Tess open?</h2>
      <p>
        Tess saw titles, publishers, dates and source types. She could open up
        to two notes per question. Select a case to check the quotes behind her
        decision.
      </p>
      <div className="quality-tabs" role="group" aria-label="Catalogue order">
        {["First order", "Reversed order"].map((name, i) => (
          <button
            key={name}
            aria-pressed={round === i}
            onClick={() => select(i)}
          >
            {name}
          </button>
        ))}
      </div>
      <p>
        <b>
          {s.correct}/{s.n} actions matched · {s.grounded}/{s.n} also met the
          quote checks.
        </b>
        <br />
        Tess found all required sources in {s.complete} cases. Keyword ranking
        covered {s.top_one} with one result and {s.top_two} with two. Tess
        stopped after one note on {s.single} questions and used both reads on{" "}
        {s.n - s.single}.
      </p>
      {changed >= 0 && (
        <button className="evBack" onClick={() => pick(changed)}>
          Inspect the decision that changed →
        </button>
      )}
      <div className="evGrid">
        <div className="evChoices">
          {study.journeys.map(({ task, runs }, i) => {
            const r = present(runs[round]);
            return (
              <button
                key={task.id}
                aria-pressed={i === index}
                onClick={() => pick(i)}
              >
                <strong>{task.question}</strong>
                <small>
                  {actions[r.action]} · {r.chosen.length} opened
                  {!r.grounded ? " · Check evidence" : ""}
                </small>
              </button>
            );
          })}
        </div>
        <Detail
          key={index + "-" + round}
          round={round}
          journey={present(study.journeys[index])}
          docs={study.documents}
        />
      </div>
      <details>
        <summary>Study limits and workload</summary>
        <p>
          Across orders, {study.first_changes.length} first choices and{" "}
          {study.action_changes.length} final actions differed. These are two
          readings of the same ten questions.
        </p>
        <p>
          This order used {s.calls} calls and {s.tokens.toLocaleString("en-GB")}{" "}
          tokens. Model time p95 was {(s.p95_ms / 1000).toFixed(2)} s per
          investigation. Failed reads · {s.failed}.
        </p>
        <p>
          Public UK records are condensed into dated notes. No live browsing or
          customer data. Labels and quote checks were authored for this study.
          The reason is a category selected by Terra. Matching a phrase cannot
          prove a conclusion. No release change.
        </p>
        <p>
          {study.binding.model} · {study.binding.version} · {study.recording}
        </p>
      </details>
      <div className="evActions">
        <button onClick={() => setStudy("authority")}>
          Follow the conflict onto the web
        </button>
        <button onClick={() => setStudy("calibration")}>
          Review when Tess should ask
        </button>
      </div>
    </section>
  );
}
