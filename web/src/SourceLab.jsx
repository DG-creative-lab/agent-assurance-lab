import { impactReasons } from "./sourceChange.mjs";
import React, { useState } from "react";

const names = {
  grind: "Grind · Decaf",
  owens: "Owens · Decaf",
  box: "The Coffee Pod · Mixed box",
  trio: "Roastworks · Taster Trio",
  range: "Roastworks · Range",
  colombia: "Roastworks · Colombia",
  rave: "RAVE · Decaf",
};
const percent = (value) =>
  value == null ? "Unmeasured" : Math.round(value * 100) + "%";

function Routes({ study }) {
  const { baseline, candidate, target_answers } = study;
  const [id, select] = useState("trio");
  const row = baseline.pages.find((p) => p.page === id);
  const test = candidate.pages.find((p) => p.page === id);
  return (
    <>
      <p>
        {target_answers} of {study.answers} answers cited at least one of the
        seven pages under our proposed matching rule. The current workflow
        reached {baseline.answers} of these answers. Each answer can cite
        several pages.
      </p>
      <div className="evGrid">
        <div className="evChoices" aria-label="Merchant pages">
          {baseline.pages.map((page) => (
            <button
              key={page.page}
              aria-pressed={id === page.page}
              onClick={() => select(page.page)}
            >
              <strong>{names[page.page]}</strong>
              <small>
                {page.queued} of {page.expected} cases queued
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail">
          <div className="evMeta">
            Page matching · {row.expected} expected cases
          </div>
          <h2>{names[id]}</h2>
          <div className="evSteps">
            <div>
              <b>Current rule · {row.queued} queued</b>
              <p>
                The saved page has a clean URL. Tess ignores campaign tags but
                keeps Google’s extra parameters.
              </p>
            </div>
            <div>
              <b>Trial rule · {test.queued} queued</b>
              <p>
                Ignore the two observed Google tracking formats when finding
                cases. Preserve variant, country and currency. This rule is only
                in the benchmark.
              </p>
            </div>
          </div>
          <a href={row.url} target="_blank" rel="noreferrer">
            Visit merchant page ↗
          </a>
          {!!row.misses.length && (
            <details>
              <summary>{row.misses.length} missed by the current rule</summary>
              <p>Study channel, question number and repeat</p>
              <p>{row.misses.join(" · ")}</p>
            </details>
          )}
        </div>
      </div>
    </>
  );
}

function Revisions({ revisions, claims }) {
  const [index, select] = useState(0);
  const row = revisions.cases[index];
  const prior = claims.rows.find((x) => x.topic === row.topic);
  return (
    <>
      <p>
        The page rule flagged all {revisions.cases.length} revisions.
        Claim-aware priority sends {claims.score.tp + claims.score.extra} to
        review and leaves{" "}
        {claims.rows.filter((r) => r.priority === "watch").length} on watch.
        Review precision rises from {percent(revisions.score.precision)} to{" "}
        {percent(claims.score.precision)} on these examples. All reminders
        remain visible. Of the {claims.score.tp + claims.score.missed} revisions
        labelled useful, {claims.score.missed} moved to watch. The six unchanged
        facts use authored claims with assumed support. The other six use
        recorded reader assessments.
      </p>
      <div className="evGrid">
        <div className="evChoices">
          {revisions.cases.map((item, i) => (
            <button
              key={item.topic}
              aria-pressed={i === index}
              onClick={() => select(i)}
            >
              <strong>{item.topic}</strong>
              <small>
                {item.material ? "Added evidence" : "Same selected fact"} ·{" "}
                {claims.rows.find((x) => x.topic === item.topic)?.priority ===
                "watch"
                  ? "Watch"
                  : "Review"}
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail">
          <div className="evMeta">{row.before.product}</div>
          <h2>{row.topic}</h2>
          <div className="evSteps">
            <div>
              <b>{prior.claim}</b>
              <p>
                {prior.origin} ·{" "}
                {prior.priority === "watch" ? "Watch" : "Review"}
              </p>
              <p>{impactReasons[prior.reason]}</p>
            </div>
            <div>
              <b>Earlier note</b>
              <p>{row.before.text}</p>
            </div>
            <div>
              <b>Revised note</b>
              <p>{row.after}</p>
            </div>
          </div>
          <div className="evNext">
            <b>
              {row.material
                ? "Review warranted"
                : prior.priority === "watch"
                  ? "Same fact kept on watch"
                  : "Potentially unnecessary review"}
            </b>
            <p>
              {row.material
                ? "The longer note adds a detail relevant to the test claim. Both notes describe the same page."
                : "The selected fact is consistent across the notes. The wording or scope changed. The original page rule flagged every text difference."}
            </p>
          </div>
          <a href={row.before.url} target="_blank" rel="noreferrer">
            Visit merchant page ↗
          </a>
        </div>
      </div>
    </>
  );
}

export default function SourceLab({ study, claims }) {
  const [review, choose] = useState(false);
  const { baseline, candidate, revisions } = study;
  return (
    <div className="sourceReplay">
      <h2>Which source changes deserve a review?</h2>
      <p>
        {study.day} · {study.policy} · {claims.policy} · Offline replay. These
        are edited notes from public pages. A difference between notes cannot
        establish when a merchant changed an offer.
      </p>
      <div className="study-metrics">
        <div>
          <strong>{percent(baseline.score.recall)}</strong>Current routing
          recall
        </div>
        <div>
          <strong>{percent(candidate.score.recall)}</strong>Trial routing recall
        </div>
        <div>
          <strong>{percent(claims.score.precision)}</strong>Claim review
          precision
        </div>
      </div>
      <div
        className="quality-tabs"
        role="group"
        aria-label="Benchmark question"
      >
        <button aria-pressed={!review} onClick={() => choose(false)}>
          Did we find the cases?
        </button>
        <button aria-pressed={review} onClick={() => choose(true)}>
          Was a review useful?
        </button>
      </div>
      {review ? (
        <Revisions revisions={revisions} claims={claims} />
      ) : (
        <Routes study={study} />
      )}
      <p className="quiet">
        Exploratory labels · The trial rule was designed after inspecting these
        links. The claim rules were developed on these same notes. The review
        sample is balanced by design. Neither result estimates production
        performance.
      </p>
    </div>
  );
}
