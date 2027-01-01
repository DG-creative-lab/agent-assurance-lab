import { present } from "./features/lab/schema";
type Group = Recording["panel"]["groups"][number];
type Saved = Recording["recorded"];
import type { Recording } from "./features/lab/challenges";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

function Family({
  names,
  flagged,
  outcomes,
  results,
  group,
}: {
  names: Record<string, string>;
  flagged: (group: Group) => boolean;
  outcomes: Saved["analysis"]["outcomes"];
  results: Map<string, Saved["report"]["rows"][number]["result"]>;
  group: Group;
}) {
  const { topic, product, claim, passage, source, kind, variants } = group;
  const count = variants.filter((v) => present(outcomes[v.id]).match).length;
  return (
    <details className="quality">
      <summary>
        {topic} · {count}/3
        <small>
          {names[kind]} · {product}
          {flagged(group) && " · Check excerpt"}
        </small>
      </summary>
      {source ? (
        <>
          <p>
            Saved merchant note · UK study Q{source.q} ·{" "}
            {source.cited ? "Cited page" : "Additional page"}
          </p>
          <blockquote>{passage}</blockquote>
          <a href={source.source} target="_blank" rel="noreferrer">
            Original page ↗
          </a>
          {group.id === "alias" && (
            <p>
              In the earlier merchant replay, Terra returned insufficient
              evidence for the same Original and Vertuo claim using this same
              note. The new reading differs. Both readings need review.
            </p>
          )}
          <p>Each line below is a test claim about the note.</p>
        </>
      ) : (
        <p>Fixed claim · {claim}</p>
      )}
      {variants.map((v) => {
        const { prediction, match, missing_anchors } = present(outcomes[v.id]);
        const assessment = present(results.get(v.id)).assessment;
        return (
          <div key={v.id} className="judgment">
            <p>{v.claim || v.passage}</p>
            <strong>
              {match ? "Match" : "Review"} · Terra {prediction}
            </strong>
            <p>
              Provisional label · {v.expected}. {v.why}
            </p>
            {assessment?.quote && <blockquote>{assessment.quote}</blockquote>}
            {missing_anchors.length > 0 && (
              <p>
                {missing_anchors.every((a) =>
                  assessment?.quote.toLowerCase().includes(a.toLowerCase()),
                )
                  ? "The exact phrase differs only in capitalisation. Inspect the quote in context."
                  : "Check whether the excerpt needs “" +
                    missing_anchors.join("” and “") +
                    "”."}
              </p>
            )}
            <small>
              {assessment?.reason || "Failed read"} · {v.id}
            </small>
          </div>
        );
      })}
    </details>
  );
}

export default function ChallengeLab({
  panel,
  recorded,
}: Recording & Controls) {
  const { report, analysis } = recorded;
  const { total, outcomes } = analysis;
  const results = new Map(report.rows.map((r) => [r.id, r.result]));
  const names: Record<string, string> = {
    merchant: "Merchant notes",
    fictional: "Changed evidence",
    control: "Stable controls",
  };
  const mismatch = (g: Group) =>
    g.variants.some((v) => !present(outcomes[v.id]).match);
  const flagged = (g: Group) =>
    g.variants.some((v) => present(outcomes[v.id]).missing_anchors.length);
  const groups = [...panel.groups].sort(
    (a, b) =>
      Number(mismatch(b)) - Number(mismatch(a)) ||
      Number(flagged(b)) - Number(flagged(a)),
  );

  const [filter, setFilter] = useState("all");
  const visible = groups.filter(
    (g) =>
      filter === "all" ||
      g.kind === filter ||
      (filter === "miss" && mismatch(g)) ||
      (filter === "flag" && flagged(g)),
  );
  return (
    <section className="memoryLab">
      <h2>Does one changed detail change the answer?</h2>
      <p>
        {report.binding.name} {report.binding.version} · {report.binding.model}{" "}
        · Recorded checks. Each group has three cases. Seven groups use saved
        notes from the UK shopping study. The test claims are hypothetical and
        the labels still need independent review.
      </p>
      <div className="quality">
        <div className="study-metrics">
          <span>
            <strong>
              {total.matches}/{total.cases}
            </strong>
            Label matches
          </span>
          <span>
            <strong>
              {total.complete}/{total.families}
            </strong>
            All three match
          </span>
          <span>
            <strong>{total.quote_flags}</strong>Excerpts to check
          </span>
        </div>
        <p>
          Disagreements include {total.wrong_decisive} decisive and{" "}
          {total.missed_decisive} insufficient verdicts · {total.failures}{" "}
          failed reads
        </p>
        <details>
          <summary>How to read these results</summary>
          <p>
            For merchant notes the claim changes. For fictional products a
            detail in the passage changes. The controls vary distracting
            information while keeping the expected answer fixed. Excerpt flags
            identify matching verdicts whose quotes omit an expected phrase. An
            alternative quote may still be valid.
          </p>
          <p>
            These public examples can guide improvements. They cannot authorise
            a release.
          </p>
          {Object.entries(analysis.by_kind).map(([k, s]) => (
            <p key={k}>
              {names[k]} · {s.matches}/{s.cases} labels · {s.complete}/
              {s.families} complete groups
            </p>
          ))}
        </details>
      </div>
      <div className="quality-tabs" role="group" aria-label="Challenge groups">
        {Object.entries({
          all: "All groups",
          miss: "Disagreements",
          flag: "Check excerpts",
          ...names,
        }).map(([key, label]) => (
          <button
            key={key}
            aria-pressed={key === filter}
            onClick={() => setFilter(key)}
          >
            {label}
          </button>
        ))}
      </div>
      <small aria-live="polite">
        {visible.length} groups · All three cases stay together
      </small>
      {visible.map((g) => (
        <Family
          {...{ names, flagged, outcomes, results }}
          key={g.id}
          group={g}
        />
      ))}
    </section>
  );
}
