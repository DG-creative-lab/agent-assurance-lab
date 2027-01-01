import { present, entries } from "./features/lab/schema";
type Study = Recording["study"];
type Panel = Study["mixed"];
type Reviews = Study["reviews"]["mixed"];
import type { Recording } from "./features/lab/generalisation";
import type { Controls } from "./features/lab/viewer";
import { useState } from "react";

function AlertTest({ folds, scores }: Pick<Study, "folds" | "scores">) {
  const [index, select] = useState(0);
  const [plain, toggle] = useState(false);
  const fold = present(folds[index]);
  const mode = plain ? "reformatted" : "flagged";
  const result = scores[mode];
  return (
    <>
      <h2>Can Tess spot unnecessary alerts?</h2>
      <p>
        The original review policy raised 16 alerts on 24 notes about UK offers.
        Three alerts were unnecessary. For each merchant, Tess learned a single
        test from the other two merchants and tried it on the unseen one.
      </p>
      <div className="evNext">
        <b>Reject the shortcut</b>
        <p>
          All three trials selected the same condition. Check notes with at
          least two sentence endings. Try replacing internal full stops with
          line breaks. The prices and wording stay the same.
        </p>
        <div className="evActions">
          <button aria-pressed={!plain} onClick={() => toggle(false)}>
            Original notes
          </button>
          <button aria-pressed={plain} onClick={() => toggle(true)}>
            Use line breaks
          </button>
        </div>
        <p aria-live="polite">
          Across all merchants · {result.checks} flagged for a second look ·{" "}
          {result.found.length} of 3 false alerts caught ·{" "}
          {result.unnecessary.length} extra checks
        </p>
      </div>
      <div className="evGrid">
        <div className="evChoices">
          {folds.map((row, i) => (
            <button
              key={row.merchant}
              aria-pressed={index === i}
              onClick={() => select(i)}
            >
              <strong>{row.merchant}</strong>
              <small>
                {row[mode].length} of {row.alerts.length} alerts flagged
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail">
          <div className="evMeta">Held out · {fold.merchant}</div>
          <p>
            Learned from{" "}
            {folds
              .filter((_, i) => i !== index)
              .map((row) => row.merchant)
              .join(" and ")}
            .
          </p>
          <div className="evSteps">
            {fold.alerts.map((id) => (
              <div key={id}>
                <b>
                  {fold.errors.includes(id) ? "False alert" : "Review required"}{" "}
                  · {fold[mode].includes(id) ? "Flagged" : "No flag"}
                </b>
                <p style={{ whiteSpace: "pre-line" }}>
                  {plain
                    ? present(fold.notes[id]).replace(/\. +/g, "\n")
                    : present(fold.notes[id])}
                </p>
                <small>{id}</small>
              </div>
            ))}
          </div>
        </div>
      </div>
      <details>
        <summary>Evidence and limitations</summary>
        <p>
          Two blind AI reviewers previously agreed with the reference
          priorities. These are authored summaries of dated public offers. The
          same writing style appears across merchants. This exploratory check
          changes only the text seen by the learned test. Original priorities
          stay fixed.
        </p>
        <p>
          Seven text measurements were available. Each trial selected a
          threshold using training alerts only. Strong performance across
          merchants can still reflect how the notes were written.
        </p>
      </details>
    </>
  );
}

const names = { simple: "Short prompt", skill: "Review skill" };
function Reading({
  name,
  result,
}: {
  name: string;
  result?: Panel["results"][string][string];
}) {
  return (
    <div>
      <b>
        {name} · {result?.verdict || "Read failed"}
      </b>
      <p>{result?.reason}</p>
      {result && (
        <details>
          <summary>Exact passage</summary>
          <p>{result.quote}</p>
        </details>
      )}
    </div>
  );
}

function MerchantTest({
  panel,
  reviews,
  initial,
  first,
}: {
  panel: Panel;
  reviews: Reviews;
  initial: string;
  first: string;
}) {
  const [id, pick] = useState(initial);
  const [key, choose] = useState(first);
  const idea = present(panel.discoveries[id]),
    score = panel.scores[id],
    example = present(panel.examples[key]);
  const test = panel.results[id]?.[key];
  return (
    <>
      <div className="evGrid">
        <div className="evChoices">
          {Object.entries(panel.discoveries).map(([code, r]) => (
            <button
              key={code}
              aria-pressed={code === id}
              onClick={() => pick(code)}
            >
              <strong>
                {
                  entries(names).find(([name]) =>
                    code.startsWith(name + "-"),
                  )?.[1]
                }{" "}
                · {code.slice(-1)}
              </strong>
              <small>
                {r?.route === "candidate"
                  ? "Proposed relationship"
                  : r
                    ? "No proposal"
                    : "Read failed"}
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail" key={id}>
          <div className="evMeta">
            {id.endsWith("1") ? "Original order" : "Reversed order"}
          </div>
          <h3>{idea?.lesson || "No valid response"}</h3>
          <p>{idea?.boundary}</p>
          {idea && (
            <p>
              <b>How to test it</b>
              <br />
              {idea.test}
            </p>
          )}
          {!!idea?.citations.length && (
            <details>
              <summary>Check the discovery evidence</summary>
              {idea.citations.map(({ source, quote }) => (
                <p key={source}>
                  <b>
                    {present(panel.notes[source]).publisher} ·{" "}
                    {present(panel.notes[source]).date}
                  </b>
                  <br />
                  {quote}
                </p>
              ))}
            </details>
          )}
          {score && (
            <>
              <p>
                <b>Held-out decisions</b> · {score.exact}/{score.total} matched
                with the idea · {present(panel.scores.alone).exact}/
                {score.total} without it
              </p>
              <p>
                Both reviewers found the idea relevant to{" "}
                {present(score.applicable).length} of {score.total} claims. Tess
                reported using it on {present(score.applied).length}.
              </p>
              <details>
                <summary>Read both blind assessments</summary>
                {Object.values(present(panel.assessments[id])).map((r, i) => (
                  <p key={i}>
                    <b>Reviewer {i + 1}</b>
                    <br />
                    {r.reason}
                  </p>
                ))}
              </details>
            </>
          )}
        </div>
      </div>
      {score && (
        <div className="evNext">
          <label>
            Test on a different merchant
            <select value={key} onChange={(e) => choose(e.target.value)}>
              {Object.entries(panel.examples).map(([k, row]) => (
                <option value={k} key={k}>
                  {k.toUpperCase()} · {row.note.publisher} ·{" "}
                  {score.regressed.includes(k)
                    ? "Regression"
                    : present(score.overreach).includes(k)
                      ? "Outside scope"
                      : present(score.applicable).includes(k)
                        ? "Relevant"
                        : "Control"}
                </option>
              ))}
            </select>
          </label>
          <h3>{example.claim}</h3>
          <p>
            {example.note.publisher} · {example.note.date}
            <br />
            {example.note.text}
          </p>
          <div className="evMeta">
            Blind reference · {panel.reference[key] || "Disagreement"} · Tess
            used the idea · {test?.applies || "Unknown"}
          </div>
          <div className="evSteps">
            <Reading
              name="Without idea"
              result={present(panel.results.alone)[key]}
            />
            <Reading name="With idea" result={test} />
          </div>
          <details>
            <summary>See reviewer reasons</summary>
            {Object.values(reviews).map((r, i) => (
              <p key={i}>
                <b>
                  Reviewer {i + 1} · {present(r.claims[key]).verdict}
                </b>
                <br />
                {present(r.claims[key]).reason}
              </p>
            ))}
          </details>
        </div>
      )}
    </>
  );
}

function Repeat({
  repeat,
  reviews,
}: {
  repeat: Study["repeat"];
  reviews: Reviews;
}) {
  const [basis, select] = useState<"blind" | "original">("blind");
  const [id, pick] = useState("02");
  const total = Object.values(
    basis === "blind" ? repeat.references : repeat.original,
  ).filter(Boolean).length;
  return (
    <>
      <h2>Did the review skill help?</h2>
      <p>
        Three paired readings of the same twelve fictional cases. Both prompts
        proposed the same five patterns every time. Only the duplicate and a
        correction changed routes between prompts.
      </p>
      <div className="evActions">
        <button
          className={basis === "blind" ? "evPrimary" : ""}
          aria-pressed={basis === "blind"}
          onClick={() => select("blind")}
        >
          Blind agreement
        </button>
        <button
          className={basis === "original" ? "evPrimary" : ""}
          aria-pressed={basis === "original"}
          onClick={() => select("original")}
        >
          Original labels
        </button>
      </div>
      <div className="evSteps">
        {entries(names).map(([arm, title]) => {
          const rounds = repeat.rounds.map((row) => row[basis][arm]);
          return (
            <div key={arm}>
              <b>
                {title} · {rounds.reduce((n, r) => n + r.exact, 0)}/{3 * total}{" "}
                matches
              </b>
              <p>
                By round · {rounds.map((r) => r.exact).join(" / ")} out of{" "}
                {total} · Pattern precision{" "}
                {Math.round(present(rounds[0]).pattern_precision * 100)}% ·
                Pattern recall{" "}
                {Math.round(present(rounds[0]).pattern_recall * 100)}%
              </p>
            </div>
          );
        })}
      </div>
      <label>
        Inspect a disagreement
        <select value={id} onChange={(e) => pick(e.target.value)}>
          {Object.entries({
            "02": "Duplicate",
            "05": "Probe and shopper",
            "06": "Different sellers",
            11: "Missing corrected SKU",
            12: "Same question on a new day",
          })
            .sort()
            .map(([k, label]) => (
              <option key={k} value={k}>
                {k} · {label}
              </option>
            ))}
        </select>
      </label>
      <p>
        Original · {repeat.original[id]}
        <br />
        Blind · {repeat.references[id] || "Disputed, excluded from blind score"}
      </p>
      {entries(names).map(([key, v]) => (
        <p key={key}>
          <b>{v}</b> ·{" "}
          {repeat.rounds.map((r) => present(r.routes[key])[id]).join(" / ")}
        </p>
      ))}
      {Object.values(reviews).map((r, i) => (
        <p key={i}>
          <b>
            Reviewer {i + 1} · {present(r.handoffs?.[id]).verdict}
          </b>
          <br />
          {present(r.handoffs?.[id]).reason}
        </p>
      ))}
    </>
  );
}

export default function GeneralisationLab({
  study,
  setStudy,
}: Recording & Controls) {
  return (
    <section className="patternStudy">
      <h1>Will a discovered pattern work for another merchant?</h1>
      <div className="evMeta">Operator replay · No release</div>
      <p>
        Tess recognised a machine compatibility restriction in three coffee
        readings. It applied to one Roastworks claim. Terra could already answer
        that claim from the merchant note alone.
      </p>
      <button className="evBack" onClick={() => setStudy("falsification")}>
        Test the ideas on harder cases
      </button>
      <h2>What did Tess discover in coffee?</h2>
      <p>
        Exploratory follow-up · Four publishers for discovery, two different
        merchants for testing. Each proposal was checked separately against the
        same four claims.
      </p>
      <MerchantTest
        panel={study.coffee}
        reviews={study.reviews.coffee}
        initial="skill-1"
        first="i"
      />
      <details>
        <summary>Compare with the first study across categories</summary>
        <p>
          Only one read proposed an idea. Both reviewers judged all eight test
          claims outside its scope. One verdict changed even though Tess said
          the idea did not apply.
        </p>
        <MerchantTest
          panel={study.mixed}
          reviews={study.reviews.mixed}
          initial="simple-2"
          first="d"
        />
      </details>
      <Repeat repeat={study.repeat} reviews={study.reviews.mixed} />
      <button className="evBack" onClick={() => setStudy("formation")}>
        Inspect the original comparison
      </button>
      <AlertTest {...study} />
      <button className="evBack" onClick={() => setStudy("transfer")}>
        Compare original decisions
      </button>
      <details>
        <summary>Study design and limits</summary>
        <p>
          Terra · {study.usage.requests} new calls ·{" "}
          {study.usage.tokens.toLocaleString("en-GB")} tokens · p95{" "}
          {(study.usage.p95_ms / 1000).toFixed(2)} s. The first fictional round
          reuses a previous recording.
        </p>
        <p>
          Two AI reviewers labelled the claims independently and assessed
          proposals without the prompt names. These dated summaries and authored
          tests do not establish current availability or shopper outcomes. Human
          review remains open.
        </p>
      </details>
    </section>
  );
}
