import { present } from "./features/lab/schema";
import type { Recording } from "./features/lab/sources";
import type { Controls } from "./features/lab/viewer";
import HybridLab from "./HybridLab";
import { impactReasons } from "./sourceChange";
import { useState } from "react";

const names: Record<string, string> = {
  grind: "Grind · Decaf",
  owens: "Owens · Decaf",
  box: "The Coffee Pod · Mixed box",
  trio: "Roastworks · Taster Trio",
  range: "Roastworks · Range",
  colombia: "Roastworks · Colombia",
  rave: "RAVE · Decaf",
};
const percent = (value: number | null) =>
  value == null ? "Unmeasured" : Math.round(value * 100) + "%";

function Routes({
  study,
  routing,
}: {
  study: Recording["study"];
  routing: Recording["holdout"]["routing"];
}) {
  const { baseline, target_answers } = study;
  const [id, select] = useState("trio");
  const row = present(baseline.pages.find((p) => p.page === id));
  const test = present(routing.pages.find((p) => p.page === id));
  return (
    <>
      <p>
        {target_answers} of {study.answers} answers cited at least one of the
        seven pages under the study labels. The previous rule reached{" "}
        {baseline.answers} answers. The updated inbox reached {routing.answers}.
        Each answer can cite several pages.
      </p>
      <div className="evGrid">
        <div className="evChoices" aria-label="Merchant pages">
          {routing.pages.map((page) => (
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
              <b>Previous rule · {row.queued} queued</b>
              <p>
                The saved page has a clean URL. The original rule ignored
                campaign tags and kept Google’s extra parameters.
              </p>
            </div>
            <div>
              <b>Current rule · {test.hints.length} additional leads</b>
              <p>
                The inbox recognises two Google UK tracking formats. The
                original citation is preserved. Possible matches require
                verification before a claim can be assessed.
              </p>
            </div>
          </div>
          <a href={row.url} target="_blank" rel="noreferrer">
            Visit merchant page ↗
          </a>
          {!!test.hints.length && (
            <details>
              <summary>{test.hints.length} possible matches to verify</summary>
              <p>Study channel, question number and repeat</p>
              <p>{test.hints.join(" · ")}</p>
            </details>
          )}
        </div>
      </div>
    </>
  );
}

function Revisions({
  revisions,
  claims,
}: {
  revisions: Recording["study"]["revisions"];
  claims: Recording["claims"];
}) {
  const [index, select] = useState(0);
  const row = present(revisions.cases[index]);
  const prior = present(claims.rows.find((x) => x.topic === row.topic));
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

function Transfer({ holdout }: Pick<Recording, "holdout">) {
  const [index, select] = useState(0);
  const { products, overall, styles } = holdout;
  const item = present(products[index]);
  return (
    <>
      <div className="study-metrics">
        <div>
          <strong>
            {overall.tp}/{overall.tp + overall.missed}
          </strong>
          Price changes in Review
        </div>
        <div>
          <strong>
            {overall.stable_watch}/{overall.stable_watch + overall.extra}
          </strong>
          Stable prices on Watch
        </div>
        <div>
          <strong>{percent(overall.precision)}</strong>Review precision
        </div>
      </div>
      <p>
        Adding the seller’s name in a second sentence sent{" "}
        {styles.context.extra} unchanged prices to Review. Short notes sent{" "}
        {styles.compact.extra}. Look at the same price in both formats below.
      </p>
      <div className="evGrid">
        <div className="evChoices" aria-label="New products">
          {products.map((p, i) => (
            <button
              key={p.url}
              aria-pressed={i === index}
              onClick={() => select(i)}
            >
              <strong>{p.product}</strong>
              <small>
                {p.seller} · £{p.reference} → £{p.advertised}
              </small>
            </button>
          ))}
        </div>
        <div className="evDetail">
          <div className="evMeta">{item.seller} · Simulated prior claim</div>
          <h2>{item.claim}</h2>
          <p>
            One merchant page listed £{item.reference} as “{item.label}” and
            advertised £{item.advertised}. We wrote four test notes from these
            figures.
          </p>
          <div className="evSteps">
            {item.trials.map((t) => (
              <div key={t.style + String(t.changed)}>
                <b>
                  {t.changed ? "Changed price" : "Same price"} ·{" "}
                  {t.priority === "watch" ? "Watch" : "Review"}
                </b>
                <p>{t.note}</p>
                <details>
                  <summary>
                    {t.changed === (t.priority === "review")
                      ? "Why this priority?"
                      : "Why did Tess get this wrong?"}
                  </summary>
                  <p>
                    {t.reason === "quote_missing" && !t.changed
                      ? "The amount is identical. The additional sentence prevents a simple price comparison, so Tess asks for review."
                      : impactReasons[t.reason]}
                  </p>
                </details>
              </div>
            ))}
          </div>
          <a href={item.url} target="_blank" rel="noreferrer">
            Visit merchant page ↗
          </a>
        </div>
      </div>
    </>
  );
}

export default function SourceLab({
  study,
  claims,
  holdout,
  hybrid,
}: Recording & Controls) {
  const [panel, choose] = useState("hybrid");
  const { routing } = holdout;
  const { baseline, revisions } = study;
  return (
    <div className="sourceReplay">
      <h2>Which source changes deserve a review?</h2>
      <p>
        Offline replay · {holdout.day} · {routing.policy} · {holdout.policy}
      </p>
      <div
        className="quality-tabs"
        role="group"
        aria-label="Benchmark question"
      >
        <button
          aria-pressed={panel === "hybrid"}
          onClick={() => choose("hybrid")}
        >
          Rules and Terra
        </button>
        <button
          aria-pressed={panel === "transfer"}
          onClick={() => choose("transfer")}
        >
          Eight new products
        </button>
        <button
          aria-pressed={panel === "routes"}
          onClick={() => choose("routes")}
        >
          Did we find the cases?
        </button>
        <button
          aria-pressed={panel === "notes"}
          onClick={() => choose("notes")}
        >
          Was a review useful?
        </button>
      </div>
      {panel === "hybrid" ? (
        <HybridLab recording={hybrid} />
      ) : panel === "transfer" ? (
        <Transfer holdout={holdout} />
      ) : panel === "routes" ? (
        <>
          <div className="study-metrics">
            <div>
              <strong>{baseline.score.tp}</strong>Previous matches
            </div>
            <div>
              <strong>{routing.score.tp - baseline.score.tp}</strong>Possible
              matches added
            </div>
            <div>
              <strong>
                {routing.score.tp}/{routing.score.tp + routing.score.missed}
              </strong>
              Expected links found
            </div>
          </div>
          <Routes study={study} routing={routing} />
        </>
      ) : (
        <Revisions revisions={revisions} claims={claims} />
      )}
      <p className="quiet">
        {panel === "hybrid"
          ? "Recorded comparison only. Hybrid usage is estimated from the calls each route would select. Times cover model calls. The examples are constructed and do not qualify a release."
          : panel === "transfer"
            ? "The price rule was frozen before product selection. The 32 tests use eight products with constructed notes and prior assessments. They measure sensitivity to wording. They cannot establish a merchant’s price history."
            : panel === "routes"
              ? "These tracking formats came from the original study. The result measures discovery on those links. Matching page contents remain unverified."
              : "The original claim rules were developed on these same notes. The sample is balanced by design. It cannot estimate production performance."}
      </p>
    </div>
  );
}
