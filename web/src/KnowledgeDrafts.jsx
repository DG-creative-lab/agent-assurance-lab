import React, { useState } from "react";

const title = {
  case: "Single incident",
  pattern: "Possible pattern",
  challenge: "Evidence changed",
};

function Details({ draft, knowledge, state }) {
  if (draft.belief) {
    const belief = knowledge.beliefs[draft.belief];
    return (
      <>
        <b>{belief.statement}</b>
        {belief.facts
          .filter((f) => f.file === draft.source)
          .map((f, i) => (
            <blockquote key={i}>{f.quote}</blockquote>
          ))}
        <b>Replacement at the time of review</b>
        <pre>{state.files.find((f) => f.id === draft.trigger)?.text}</pre>
      </>
    );
  }
  return Object.keys(draft.evidence).map((id) => {
    const {
      capture: c,
      comparison: m,
      acquisition: a,
    } = state.artefacts.find((item) => item.id === id).data;
    return (
      <div key={id}>
        <b>
          {id === draft.replaces
            ? "Before correction"
            : id === draft.case
              ? "New observation"
              : "Earlier observation"}{" "}
          · {c.captured}
        </b>
        <p>
          {m.target} · {m.seller || "Seller unknown"} · {c.market} · {c.surface}{" "}
          · {a.origin.replaceAll("_", " ")}
        </p>
        <p>{c.question}</p>
        <blockquote>{c.answer}</blockquote>
        <p>
          Intended SKU {m.expected_sku || "unknown"} · Selected{" "}
          {m.selected_sku || "unknown"}
        </p>
        {(m.quoted || m.landed) && (
          <p>
            {m.currency} · Quoted {m.quoted || "unknown"} · Store{" "}
            {m.landed || "unknown"} · {m.landing_date || "Visit date unknown"}
          </p>
        )}
      </div>
    );
  });
}

function Draft({ draft, knowledge, state, change, edit }) {
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  async function submit(event) {
    event.preventDefault();
    if (busy) return;
    const note = new FormData(event.currentTarget).get("note");
    wait(true);
    try {
      await change("review-draft", {
        draft: draft.id,
        choice: event.nativeEvent.submitter.value,
        note,
      });
    } catch (err) {
      fail(err.message);
      wait(false);
    }
  }
  const current = draft.status === "pending";
  const mission = knowledge.missions[draft.case];
  const belief = knowledge.beliefs[draft.belief];
  return (
    <article className="kbEntry">
      <div className="evMeta">
        {title[draft.route]} · {draft.status} · Revision {draft.revision}
      </div>
      <h3>{draft.statement}</h3>
      {mission && (
        <p>
          {mission.target} · {mission.market} · {mission.surface} ·{" "}
          {mission.captured}
        </p>
      )}
      <p>{draft.reason}</p>
      <p>
        <b>How to check</b>
        <br />
        {draft.challenge}
      </p>
      <details>
        <summary>Inspect evidence</summary>
        <Details {...{ draft, knowledge, state }} />
        <small>
          {draft.policy} · Trigger {draft.trigger}
        </small>
      </details>
      {draft.review && (
        <p>
          {draft.review.actor} · {draft.review.choice} at revision{" "}
          {draft.review.revision} · {draft.review.note}
        </p>
      )}
      {current && edit && (
        <form onSubmit={submit}>
          <label>
            Review note
            <textarea
              name="note"
              required
              maxLength={700}
              placeholder="What makes this worth keeping or dismissing?"
            />
          </label>
          {error && <p role="alert">{error}</p>}
          <div className="evActions">
            <button className="evPrimary" value="kept" disabled={busy}>
              Keep for review
            </button>
            <button value="dismissed" disabled={busy}>
              Dismiss
            </button>
          </div>
        </form>
      )}
      {draft.status === "kept" && draft.route === "pattern" && (
        <p>
          Check each case against a merchant offer. Propose a pattern once both
          beliefs are recorded.
        </p>
      )}
      {draft.decision && (
        <p>
          Linked to the decision at revision{" "}
          {knowledge.beliefs[draft.decision].revision}.
        </p>
      )}
      {edit &&
        !draft.decision &&
        draft.status === "kept" &&
        mission &&
        draft.route !== "pattern" &&
        (belief ? (
          <button
            className="evBack"
            onClick={() => edit("belief", { ...belief, fromDraft: draft.id })}
          >
            Revisit decision
          </button>
        ) : !Object.values(knowledge.offers).some(
            (o) => o.status === "current" && o.market === mission.market,
          ) ? (
          <p>Record an offer for {mission.market} to check this draft.</p>
        ) : (
          <button
            className="evBack"
            onClick={() =>
              edit("belief", {
                case: draft.case,
                statement: draft.statement,
                challenge: draft.challenge,
                facts: [],
                decision: "",
                draft: true,
                fromDraft: draft.id,
              })
            }
          >
            Check against a merchant offer
          </button>
        ))}
    </article>
  );
}

export default function KnowledgeDrafts({ knowledge, ...props }) {
  const rows = Object.values(knowledge.drafts).sort(
    (a, b) => b.revision - a.revision,
  );
  const pending = rows.filter((d) => d.status === "pending");
  const history = rows.filter((d) => d.status !== "pending");
  return (
    <section className="kbDrafts" aria-label="Knowledge drafts">
      <h3>Tess’s drafts · {pending.length} to review</h3>
      <p>
        Offline review of permitted handoffs and changes to saved offers.
        Keeping a draft saves it here. Only you can record a belief.
      </p>
      {!rows.length && (
        <p>
          Record an answer with public or authorised access, the intended and
          selected SKUs, and any prices and visit date you know.
        </p>
      )}
      {pending.map((d) => (
        <Draft key={d.id} draft={d} knowledge={knowledge} {...props} />
      ))}
      {!!history.length && (
        <details>
          <summary>Reviewed and withdrawn · {history.length}</summary>
          {history.map((d) => (
            <Draft key={d.id} draft={d} knowledge={knowledge} {...props} />
          ))}
        </details>
      )}
    </section>
  );
}
