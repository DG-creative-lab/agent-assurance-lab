import type {
  Knowledge,
  KnowledgeDraft,
  ReviewState,
  Change,
  Edit,
  Case,
} from "./features/knowledge/contracts";
type Context = { state: ReviewState; knowledge: Knowledge };
type Props = Context & { change: Change; edit: Edit | null };
import React, { useState } from "react";

const title = {
  case: "Single incident",
  pattern: "Possible pattern",
  challenge: "Evidence changed",
};

function Details({
  draft,
  knowledge,
  state,
}: Context & { draft: KnowledgeDraft }) {
  if (draft.belief) {
    const belief = draft.belief ? knowledge.beliefs[draft.belief] : undefined;
    if (!belief) return <p>Original belief unavailable.</p>;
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
    const item = state.artefacts.find(
      (item): item is Case => item.kind === "investigation" && item.id === id,
    );
    if (!item) return <p key={id}>Original answer unavailable.</p>;
    const { capture: c, comparison: m, acquisition: a } = item.data;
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
          · {(a?.origin ?? "unknown").replaceAll("_", " ")}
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

function Draft({
  draft,
  knowledge,
  state,
  change,
  edit,
}: Props & { draft: KnowledgeDraft }) {
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    const submitter =
      event.nativeEvent instanceof SubmitEvent
        ? event.nativeEvent.submitter
        : null;
    event.preventDefault();
    if (busy || !(submitter instanceof HTMLButtonElement)) return;
    const note = new FormData(event.currentTarget).get("note");
    wait(true);
    try {
      await change("review-draft", {
        draft: draft.id,
        choice: submitter.value,
        note,
      });
    } catch (err) {
      fail(err instanceof Error ? err.message : "Review unavailable.");
      wait(false);
    }
  }
  const current = draft.status === "pending";
  const mission = knowledge.missions[draft.case];
  const belief = draft.belief ? knowledge.beliefs[draft.belief] : undefined;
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
          {knowledge.beliefs[draft.decision]?.revision ?? "unavailable"}.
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

export default function KnowledgeDrafts({ knowledge, ...props }: Props) {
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
