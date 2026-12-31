import ProjectKnowledge from "./ProjectKnowledge";
import React, { useState } from "react";
import { firstChange, impactReasons, linkedClaim } from "./sourceChange.mjs";
import { outcomes } from "./Investigation";

const when = (value) => new Date(value).toLocaleString();
const reasons = {
  first: "First eligible copy for this product and page.",
  changed: "The text differs from the previous eligible copy.",
  duplicate: "The page text is unchanged. No additional review was queued.",
  older: "A newer copy is already available.",
  unmatched: "No current case cites this page in the same market.",
  ineligible: "This file is not an eligible dated web source.",
};
function FileText({ file, label }) {
  return (
    file && (
      <details>
        <summary>
          {label} · {file.name}
        </summary>
        <pre>{file.text}</pre>
      </details>
    )
  );
}
function Impacts({ state, event, caseId }) {
  if (event.discovery_only?.includes(caseId))
    return (
      <div>
        <b>
          Possible match ·{" "}
          {state.artefacts.find((a) => a.id === caseId)?.data.capture.question}
        </b>
        <p>
          The citation has Google UK tracking parameters. The saved page has the
          same host, path and market. Confirm the product and save the exact
          cited page before reviewing the claim.
        </p>
      </div>
    );
  const impact = event.impacts?.[caseId];
  if (!impact)
    return (
      <div>
        <b>Page match</b>
        <p>
          This event has no linked claim assessment. Open the case to review a
          claim.
        </p>
      </div>
    );
  return impact.claims.map((entry) => {
    const item = linkedClaim(state, caseId, entry);
    return (
      <div key={entry.ref.join("-")}>
        <b>{item?.claim || "Prior claim unavailable"}</b>
        <p>
          {item
            ? impactReasons[entry.reason]
            : "Open the original case to check the evidence."}
        </p>
        {item && (
          <details>
            <summary>
              {item.origin} · {outcomes[item.verdict]} · Earlier check
            </summary>
            <p>{item.quote || "No decisive quote recorded."}</p>
            {entry.file !== event.previous && (
              <FileText
                file={state.files.find((f) => f.id === entry.file)}
                label="Reviewed copy"
              />
            )}
          </details>
        )}
      </div>
    );
  });
}

function CaseReview({
  item,
  event,
  task,
  state,
  openItem,
  change,
  actions,
  log,
}) {
  const [error, fail] = useState(""),
    [busy, setBusy] = useState(false);
  const capture = item.data.capture;
  const hint = event?.discovery_only?.includes(item.id);
  const watching = event?.impacts?.[item.id]?.priority === "watch";
  const run = state.evidence_runs?.findLast(
    (r) => r.artefact === item.id && r.decision,
  );
  const review = state.citation_reviews?.findLast(
    (r) => r.artefact === item.id,
  );
  const reading = state.citation_checks?.findLast(
    (r) => r.artefact === item.id && r.assessment,
  );
  const current = log.current.includes(item.id);
  const file = (id) => state.files.find((f) => f.id === id);
  const currentCopy =
    event &&
    state.source_checks.find(
      (check) => check.file === (log.source_files?.[event.id] ?? event.file),
    );
  const excerpt =
    event?.previous &&
    firstChange(file(event.previous), file(currentCopy.file));
  async function acknowledge() {
    setBusy(true);
    try {
      await change("acknowledge-source", task);
    } catch (e) {
      fail(e.message);
      setBusy(false);
    }
  }
  return (
    <>
      <div className="evMeta">
        {capture.surface} · {capture.market} · {capture.captured}
      </div>
      <h2>{capture.question}</h2>
      <div className="evSteps">
        {event && (
          <div>
            <b>What changed</b>
            <p>
              {reasons[event.outcome]} {event.product} · Captured{" "}
              {currentCopy.captured}
            </p>
            {excerpt && (
              <div className="evDiff">
                <small>First text difference</small>
                <p>Earlier · {excerpt.earlier}</p>
                <p>Latest · {excerpt.latest}</p>
              </div>
            )}
            <FileText file={file(event.previous)} label="Earlier copy" />
            <FileText file={file(currentCopy.file)} label="Current copy" />
          </div>
        )}
        {event && <Impacts state={state} event={event} caseId={item.id} />}
        <div>
          <b>Recorded answer</b>
          <p>
            {capture.answer.slice(0, 300)}
            {capture.answer.length > 300 ? "…" : ""}
          </p>
        </div>
        {!event && (
          <div>
            <b>Saved assessment</b>
            {!current && (
              <p>Corrected observation · Historical evidence only</p>
            )}
            {run && (
              <p>
                {outcomes[run.decision.action]} · {run.decision.reason}
              </p>
            )}
            {reading && (
              <p>
                Reader · {reading.plan.claim} ·{" "}
                {outcomes[reading.assessment.verdict]}
              </p>
            )}
            {review && (
              <p>
                Analyst · {review.claim} · {outcomes[review.verdict]}
              </p>
            )}
            {!run && !review && !reading && (
              <p>No claim assessment recorded.</p>
            )}
          </div>
        )}
      </div>
      {event && (
        <div className="evNext">
          <div className="evMeta">Proposed next step</div>
          <b>
            {hint
              ? "Compare the original citation with this page"
              : watching
                ? "Watch · Check for changed conditions"
                : "Review the claim against the saved page"}
          </b>
          <p>
            A page match alone cannot confirm the claim or the shopper’s
            original experience. Acknowledging clears this reminder and
            preserves the assessment.
          </p>
        </div>
      )}
      <div className="evActions">
        <button className="evPrimary" onClick={() => openItem(item)}>
          Open case
        </button>
        {event && actions.includes("acknowledge") && (
          <button disabled={busy} onClick={acknowledge}>
            Acknowledge
          </button>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      {event && (
        <details>
          <summary>Why this appeared</summary>
          <p>
            Automatic check on upload by {event.actor} · {when(event.recorded)}{" "}
            ·{" "}
            {hint
              ? "Possible page match via Google UK tracking"
              : "Matched a cited page and market"}{" "}
            · No external calls
          </p>
          <pre>
            {JSON.stringify(
              {
                project: state.id,
                revision: state.revision,
                policy: event.policy,
                claim_policy: event.claim_policy,
                discovery_only: Boolean(hint),
                impact: event.impacts?.[item.id],
                trigger: "upload",
                file: event.file,
                current_file: currentCopy.file,
                ...task,
                mode: "shadow",
                operations: actions.includes("acknowledge")
                  ? ["acknowledge-source"]
                  : [],
              },
              null,
              2,
            )}
          </pre>
        </details>
      )}
    </>
  );
}

function Receipt({ entry, state, openItem }) {
  const file = state.files.find((f) => f.id === entry.file);
  const related = state.artefacts.filter(
    (a) => a.id === entry.case || entry.cases?.includes(a.id),
  );
  return (
    <>
      <div className="evMeta">
        {entry.trigger} · {entry.status}
      </div>
      <h2>{entry.label}</h2>
      <p>
        {when(entry.at)} · {entry.actor}
      </p>
      <div className="evSteps">
        <div>
          <b>Outcome</b>
          <p>{entry.detail || reasons[entry.status] || entry.status}</p>
          <FileText file={file} label="Saved file" />
        </div>
        {entry.formation && (
          <div>
            <b>Offline knowledge review · {entry.formation.route}</b>
            <p>{entry.formation.reason}</p>
          </div>
        )}
        {entry.usage?.requests != null && (
          <div>
            <b>Usage</b>
            <p>
              {entry.usage.requests} external requests
              {entry.elapsed_ms != null ? " · " + entry.elapsed_ms + " ms" : ""}
            </p>
          </div>
        )}
      </div>
      {(entry.impacts || entry.discovery_only) &&
        related.map(
          (item) =>
            (entry.impacts?.[item.id] ||
              entry.discovery_only?.includes(item.id)) && (
              <div className="evSteps" key={item.id}>
                <Impacts state={state} event={entry} caseId={item.id} />
              </div>
            ),
        )}
      {related.map((item) => (
        <button
          key={item.id}
          className="evPrimary"
          onClick={() => openItem(item)}
        >
          Open case · {item.data.capture.question}
        </button>
      ))}
      <details>
        <summary>Activity record</summary>
        <pre>{JSON.stringify(entry, null, 2)}</pre>
      </details>
    </>
  );
}

export default function ProjectReview(props) {
  const { state, log, page, go, actions, knowledgeFiles, visit, record } =
    props;
  const [index, select] = useState(0);
  const cases = state.artefacts
    .filter((a) => a.kind === "investigation")
    .reverse();
  if (page === "knowledge")
    return (
      <div className="evNotice">
        <ProjectKnowledge key={state.id} {...props} />
        <h2>Knowledge files</h2>
        <p>
          Use a dated merchant page to check whether a cited source has changed.
          Each saved copy keeps its own history.
        </p>
        <div className="evActions">
          <button className="evPrimary" onClick={knowledgeFiles}>
            Manage files · {state.files.length}
          </button>
          <button onClick={() => go("learning")}>
            Validation memory · {state.validation_cases?.length || 0}
          </button>
        </div>
        <details>
          <summary>Merchant page format</summary>
          <pre>
            {
              "Record: web\nSource: https://example.org/product?variant=2\nMarket: GB\nProduct: Product name\nCaptured: YYYY-MM-DD\nReview_by: YYYY-MM-DD\n\nExact page text"
            }
          </pre>
        </details>
        {[...state.files].reverse().map((f) => (
          <FileText key={f.id} file={f} label={when(f.created)} />
        ))}
      </div>
    );
  const inbox = page === "inbox",
    activity = page === "activity";
  const rows = activity
    ? log.events.map((entry) => ({
        entry,
        label: entry.trigger.replaceAll("_", " "),
        title: entry.file
          ? entry.label +
            " · " +
            state.files.find((f) => f.id === entry.file)?.name
          : entry.label,
        sub: entry.status + " · " + when(entry.at),
      }))
    : inbox
      ? log.pending.map((task) => {
          const item = cases.find((a) => a.id === task.case);
          const event = state.source_checks.find((e) => e.id === task.event);
          return {
            item,
            event,
            task,
            label: event.discovery_only?.includes(item.id)
              ? "Possible page match"
              : event.outcome === "first"
                ? "New source"
                : event.impacts?.[item.id]?.priority === "watch"
                  ? "Watch · Same value"
                  : event.impacts?.[item.id]
                    ? "Review claim"
                    : "Source changed",
            title: item.data.capture.question,
            sub: event.product,
          };
        })
      : cases.map((item) => ({
          item,
          label: log.current.includes(item.id)
            ? "Saved observation"
            : "Corrected",
          title: item.data.capture.question,
          sub: item.data.capture.surface + " · " + item.data.capture.captured,
        }));
  const row = rows[index];
  if (!row)
    return (
      <div className="evNotice">
        <div className="evMeta">
          {activity ? "History" : inbox ? "Review inbox" : "Cases"}
        </div>
        <h2>
          {activity
            ? "No activity yet"
            : cases.length
              ? "No source changes need review"
              : "Start with a shopper question"}
        </h2>
        <p>
          {cases.length
            ? "When a dated merchant page matches a citation, Tess checks for changes locally. Skipped matches appear in Activity."
            : "Record an answer with its citations, then add a dated copy of the merchant page to Knowledge. Tess will check for changes on upload."}
        </p>
        <div className="evActions">
          {!cases.length && actions.includes("record") && (
            <button className="evPrimary" onClick={record}>
              Record observation
            </button>
          )}
          {cases.length > 0 && (
            <button className="evPrimary" onClick={() => visit("cases")}>
              View cases
            </button>
          )}
          <button onClick={() => visit("knowledge")}>Open knowledge</button>
        </div>
      </div>
    );
  return (
    <>
      <div className="evGrid">
        <div className="evChoices">
          {rows.map((r, i) => (
            <button
              key={i}
              aria-pressed={index === i}
              onClick={() => select(i)}
            >
              <small>{r.label}</small>
              <strong>{r.title}</strong>
              <small>{r.sub}</small>
            </button>
          ))}
        </div>
        <div key={index} className="evDetail">
          {activity ? (
            <Receipt {...props} entry={row.entry} />
          ) : (
            <CaseReview {...props} {...row} />
          )}
        </div>
      </div>
      {page === "cases" && actions.includes("record") && (
        <button className="evBack" onClick={record}>
          + Record observation
        </button>
      )}
    </>
  );
}
