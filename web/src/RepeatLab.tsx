import { present } from "./features/lab/schema";
type Row = Recording["rows"][number];
type Saved = Recording["saved"];
import type { Recording } from "./features/lab/repeats";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";
import template from "../challenge-review.html?raw";

function download(
  save: Controls["save"],
  report: Saved["report"],
  rows: Row[],
) {
  const packet = {
    corpus: report.corpus,
    reviewer: "",
    cases: rows.map(({ id, input }) => ({
      id,
      input,
      verdict: "",
      quote: "",
      rationale: "",
    })),
  };
  save(
    "merchant-independent-review.html",
    "text/html",
    template.replace("__BLIND_PANEL__", () =>
      JSON.stringify(packet).replaceAll("<", "\\u003c"),
    ),
  );
}

function Case({
  report,
  outcomes,
  row,
  base,
}: {
  report: Saved["report"];
  outcomes: Saved["analysis"]["outcomes"];
  row: Row;
  base: string;
}) {
  const calls = report.rows.filter((c) => c.id === row.id);
  const status = present(outcomes[row.id]);
  return (
    <div className="judgment">
      <strong>
        {row.stage === "extended"
          ? "Fuller note"
          : row.stage === "short"
            ? "Short note"
            : "Earlier note"}{" "}
        ·{" "}
        {status.stable
          ? "Same verdict 4/4"
          : status.split
            ? "Verdict changed"
            : "Incomplete"}
      </strong>
      <blockquote>
        {row.input.passage.slice(0, base.length)}
        {row.stage === "extended" && (
          <b>{row.input.passage.slice(base.length)}</b>
        )}
      </blockquote>
      <p>
        {calls.map((c) => c.result.assessment?.verdict || "failed").join(" · ")}
      </p>
      <details>
        <summary>Reasons and quotes by round</summary>
        {calls.map(({ round, result: { assessment: a }, ms }) => (
          <div key={round}>
            <p>
              Round {round} · {a?.reason || "failed"} · {ms} ms
            </p>
            {a?.quote && <blockquote>{a.quote}</blockquote>}
          </div>
        ))}
        <small>
          {row.id} · GB · {row.input.captured}
        </small>
      </details>
    </div>
  );
}

export default function RepeatLab({ rows, saved, save }: Recording & Controls) {
  const {
    report,
    analysis: { total, outcomes },
  } = saved;
  const reviewNotes: Record<string, string> = {
    "4a0dd42e8c1b8294":
      "Does the passage establish that classic means Original?",
    "0e5353df2f973b0d":
      "Does the size option establish the unit being counted?",
    "5ef30eb76fc66fd8":
      "All four short reads inferred availability from price and an Add to cart button. Does that establish stock for this variant?",
  };
  const split = (row: Row) => present(outcomes[row.id]).split;
  const groups = Array.from(new Set(rows.map((row) => row.topic)), (topic) => {
    const cases = rows
      .filter((r) => r.topic === topic)
      .sort((a, b) => a.input.passage.length - b.input.passage.length);
    return {
      topic,
      cases,
      split: cases.some(split),
      source: present(cases[0]).source,
      note: reviewNotes[present(cases[0]).id],
    };
  }).sort(
    (a, b) =>
      Number(b.split) - Number(a.split) || Number(!!b.note) - Number(!!a.note),
  );

  const [filter, setFilter] = useState("all");
  const visible = groups.filter(
    (g) =>
      filter === "all" ||
      (filter === "split" && g.split) ||
      (filter === "review" && g.note) ||
      (filter === "paired" && g.source) ||
      (filter === "prior" && !g.source),
  );
  return (
    <section className="memoryLab">
      <h2>How consistent is Tess across four reads?</h2>
      <p>
        {report.binding.name} {report.binding.version} · {report.binding.model}{" "}
        · Four separate reads of each of {total.cases} inputs. The study
        measures consistency. Human verdicts are pending.
      </p>
      <div className="quality">
        <div className="study-metrics">
          <span>
            <strong>
              {total.stable}/{total.cases}
            </strong>
            Same verdict in all rounds
          </span>
          <span>
            <strong>{total.split}</strong>Cases with a split
          </span>
          <span>
            <strong>
              {total.matching_pairs}/{total.planned_pairs}
            </strong>
            Matching pairs of reads
          </span>
        </div>
        <details>
          <summary>How to interpret the results</summary>
          <p>
            Each case has six ways to compare two of its four reads. These pairs
            overlap. A failed read cannot count as agreement. {total.failed} of{" "}
            {total.requests} reads failed. {total.same_reason} cases received
            the same reason in every round.
          </p>
          <p>
            Each new merchant page has two notes about one test claim. The
            fuller note adds the detail in bold. A change between notes may be
            appropriate. A split means Tess changed her verdict on identical
            input. The four earlier cases are drawn from Challenge cases.
          </p>
          <p>
            The passages are dated summaries. The claims are hypothetical. Read
            times reached {total.p95_ms} ms at the 95th percentile. The run used{" "}
            {total.tokens.toLocaleString("en-GB")} tokens.
          </p>
        </details>
      </div>
      <details className="quality">
        <summary>Arrange independent review</summary>
        <p>
          Give only the blank form to two reviewers who have not seen the
          outcomes. Each saves a separate file. A third person adjudicates their
          decisions offline. Keep completed files private.
        </p>
        <button onClick={() => download(save, report, rows)}>
          Download blind review form
        </button>
      </details>
      <div
        className="quality-tabs"
        role="group"
        aria-label="Repeatability filters"
      >
        {Object.entries({
          all: "All groups",
          review: "Review first",
          split: "Split verdicts",
          paired: "New notes",
          prior: "Earlier cases",
        }).map(([value, label]) => (
          <button
            key={value}
            aria-pressed={filter === value}
            onClick={() => setFilter(value)}
          >
            {label}
          </button>
        ))}
      </div>
      <small aria-live="polite">
        {visible.length} groups · Related notes stay together
      </small>
      {visible.map(({ topic, cases, source, split, note }) => (
        <details className="quality" key={topic}>
          <summary>
            {topic}
            {split ? " · Split" : note ? " · Review" : ""}
            <small>{present(cases[0]).input.product}</small>
          </summary>
          <p>Test claim · {present(cases[0]).input.claim}</p>
          {note && (
            <p>
              <strong>Review question</strong> · {note}
            </p>
          )}
          {cases.map((row) => (
            <Case
              report={report}
              outcomes={outcomes}
              key={row.id}
              row={row}
              base={present(cases[0]).input.passage}
            />
          ))}
          {source ? (
            <a href={source} target="_blank" rel="noreferrer">
              Merchant page · {present(cases[0]).section} ↗
            </a>
          ) : (
            <small>Saved UK merchant note from Challenge cases</small>
          )}
        </details>
      ))}
    </section>
  );
}
