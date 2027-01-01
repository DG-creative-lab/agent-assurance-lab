import { present } from "./features/lab/schema";
import type { Recording } from "./features/lab/substitutions";
import type { Controls } from "./features/lab/viewer";
import { reviewPercent as pct } from "./sourceChange";
import { useState } from "react";

const routes: Record<string, string> = {
  full: "Read every case",
  original: "Current hybrid",
  scoped_change: "Narrow the price shortcut",
  delegate_changes: "Remove the change shortcut",
  delegate_retained: "Remove the same-value shortcut",
};
const descriptions: Record<string, string> = {
  scoped_change:
    "Keep a changed price in Review without a model call only when the same product and terms can be matched after restoring the earlier amount. Send ambiguous changes to the model.",
  delegate_changes:
    "Ask the model to interpret every apparent amount or pack change. Keep the shortcut for a retained value.",
  delegate_retained:
    "Ask the model to recheck even the cases where the rule found the same value. Keep the shortcut for an apparent change.",
  remove_skill:
    "Keep the task, model and routing fixed. Remove only the additional instructions from the skill.",
  model: "Compare both models with the same instructions and routing.",
  skill:
    "Replace the packaged procedure while keeping the same model and routing.",
};
const promptName = (p: string) =>
  p === "minimal" ? "Short prompt" : "With skill";
const ms = (n: number | null) =>
  n == null ? "—" : (n / 1000).toFixed(2) + " s";
const change = (n: number) => (n > 0 ? "+" : "") + n.toLocaleString();

function Decision({
  entry,
  examples,
}: {
  entry: Recording["study"]["comparisons"][number];
  examples: Recording["study"]["examples"];
}) {
  const { before, after, fixed, regressions } = entry;
  return (
    <div className="evDetail">
      <div className="evMeta">
        {entry.status === "hold"
          ? "Keep the comparison baseline"
          : "Test on fresh evidence"}
      </div>
      <h2>
        {entry.change === "remove_skill"
          ? "Try the short prompt"
          : routes[entry.change] || "Compare versions"}
      </h2>
      <p>{descriptions[entry.change]}</p>
      <div className="study-metrics">
        <div>
          <strong>
            {before.extra} → {after.extra}
          </strong>
          False alerts
        </div>
        <div>
          <strong>
            {before.missed} → {after.missed}
          </strong>
          Missed reviews
        </div>
        <div>
          <strong>
            {before.requests} → {after.requests}
          </strong>
          Model calls
        </div>
      </div>
      <p>
        Precision {pct(before.precision)} → {pct(after.precision)} · Recall{" "}
        {pct(before.recall)} → {pct(after.recall)}
      </p>
      <div className="evNext">
        <b>
          {fixed.length} corrected · {regressions.length} new errors
        </b>
        {entry.blockers.map((b) => (
          <p key={b}>{b}</p>
        ))}
        <p>
          {change(entry.token_delta)} tokens across {after.n} cases · Call p95{" "}
          {ms(before.p95_ms)} → {ms(after.p95_ms)}
        </p>
      </div>
      {fixed.length + regressions.length > 0 && (
        <div className="evSteps">
          {[...fixed, ...regressions].map((c) => (
            <div key={c.id}>
              <b>
                {fixed.includes(c) ? "Corrected" : "New error"} · {c.product}
              </b>
              <p>Claim · {present(examples[c.id]).claim}</p>
              <p>Update · {present(examples[c.id]).latest}</p>
              <p>
                Expected {c.expected === "review" ? "Review" : "Watch"} · Case{" "}
                {c.id}
              </p>
            </div>
          ))}
        </div>
      )}
      <details>
        <summary>Inspect usage and uncertainty</summary>
        <p>
          Uncertain reads {before.uncertain} → {after.uncertain} · Failures{" "}
          {before.failed} → {after.failed}
        </p>
        <p>
          Input tokens {before.input_tokens} → {after.input_tokens} · Output
          tokens {before.output_tokens} → {after.output_tokens}
        </p>
        <p>Additional reads · {entry.added_reads.join(", ") || "None"}</p>
        <p>Reads avoided · {entry.saved_reads.join(", ") || "None"}</p>
      </details>
    </div>
  );
}

export default function SubstitutionLab({
  study,
  setStudy,
}: Recording & Controls) {
  const [group, choose] = useState("Rules"),
    [index, select] = useState(0);
  const entries = study.comparisons.filter((c) =>
    group === "Rules"
      ? Boolean(routes[c.change])
      : group === "Skill"
        ? ["remove_skill", "skill"].includes(c.change)
        : c.change === "model",
  );
  const { reference, candidate } = study;
  return (
    <section className="sourceReplay">
      <h2>Which rules and skills still help Tess?</h2>
      <p>
        {reference.model} · {reference.skill} {reference.version} · 56 paired
        cases. Each comparison changes one decision at a time. Model use is
        estimated from saved calls.
      </p>
      {candidate && (
        <p>
          Imported candidate · {candidate.model} · {candidate.skill}{" "}
          {candidate.version}
        </p>
      )}
      <button className="evBack" onClick={() => setStudy("transfer")}>
        Compare on 12 new UK offers →
      </button>
      <div className="quality-tabs" role="group" aria-label="Component">
        {["Rules", "Skill", "Model"].map((name) => (
          <button
            key={name}
            aria-pressed={name === group}
            onClick={() => {
              choose(name);
              select(0);
            }}
          >
            {name}
          </button>
        ))}
      </div>
      {entries.length ? (
        <div className="evGrid">
          <div className="evChoices" aria-label="Substitution comparisons">
            {entries.map((c, i) => (
              <button
                key={i}
                onClick={() => select(i)}
                aria-pressed={index === i}
              >
                <strong>{routes[c.change] || routes[c.route]}</strong>
                <small>
                  {c.change === "remove_skill"
                    ? "Remove skill"
                    : c.change === "skill"
                      ? "Replace skill"
                      : promptName(c.prompt)}
                  {candidate && c.source !== "paired" ? " · " + c.source : ""} ·{" "}
                  {c.status === "hold" ? "Hold" : "Retest"}
                </small>
              </button>
            ))}
          </div>
          <Decision
            key={group + index}
            entry={present(entries[index])}
            examples={study.examples}
          />
        </div>
      ) : (
        <div className="evNotice">
          <h2>Waiting for a second model</h2>
          <p>
            Only {reference.model} has a recording here. A comparison needs both
            prompts on all 56 cases, with the same skill, evidence, response
            format and routing. The operator can load a completed recording at
            startup.
          </p>
        </div>
      )}
      <div className="evNext">
        <div className="evMeta">Release on hold</div>
        <p>{study.release.reason} Project uploads remain offline.</p>
      </div>
      <div className="evActions">
        <button onClick={() => setStudy("sources")}>
          See the original readings
        </button>
        <button onClick={() => setStudy("cycle")}>Learning cycle</button>
      </div>
      <details>
        <summary>Study identity and protected checks</summary>
        <p>
          Tenant scope, approvals, evidence eligibility, quote verification and
          spending limits stay fixed. Uncertain or invalid reads remain in
          Review.
        </p>
        <p>
          {study.protocol} · {study.study_id}
        </p>
        <p>Source recording · {study.reference_digest}</p>
        {candidate && <p>Imported recording · {study.candidate_digest}</p>}
      </details>
    </section>
  );
}
