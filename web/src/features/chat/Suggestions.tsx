import { stamp } from "./Library";
import type { Chat, PlanItem, SuggestionsData } from "./contracts";
export function Suggestions({
  preview,
  attach,
  file,
  basis,
  review,
  busy,
}: {
  preview: SuggestionsData;
  attach: (item: SuggestionsData["matches"][number], selected: boolean) => void;
  file: string;
  basis: PlanItem | null;
  review: (key: string, value: string | null) => void;
  busy: boolean;
}) {
  const { route, matches, excluded } = preview;
  return (
    <section className="suggestions" aria-label="Project suggestions">
      <h3>{route.name}</h3>
      <p>{route.reason}</p>
      {matches.length ? (
        <small>
          Related terms help find candidates. Review the passage before using
          it. Ratings reorder matches for this exact question in this project.
          They never attach a source.
        </small>
      ) : (
        <small>
          No matching files or plans. You can continue without them.
        </small>
      )}
      {excluded > 0 && (
        <p className="warning">
          Skipped {excluded} with expired or invalid review dates.
        </p>
      )}
      {matches.map((item) => {
        const selected = item.id === file || item.id === basis?.id;
        const literal = item.matched.filter(
          (term) => !item.related?.includes(term),
        );
        return (
          <article key={item.id}>
            <div>
              <b>{item.name}</b>
              <small>
                {item.kind === "plan" ? "Plan" : "File"} · {stamp(item.created)}{" "}
                · Search rank {item.rank}
                {literal.length > 0 && " · Matched " + literal.join(", ")}
                {item.related &&
                  item.related.length > 0 &&
                  " · Related matches · " + item.related.join(", ")}
              </small>
            </div>
            <button
              type="button"
              className="useFile"
              onClick={() => attach(item, selected)}
            >
              {selected
                ? "Remove"
                : item.kind === "plan"
                  ? "Use plan"
                  : "Use file"}
            </button>
            <p>
              {item.start > 0 ? "…" : ""}
              {item.excerpt}
            </p>
            <small>
              {item.fields.length
                ? "Fields · " + item.fields.join(", ")
                : "Reference only · no labelled fields"}
            </small>
            <div
              className="matchReview"
              role="group"
              aria-label={"Rate " + item.name}
            >
              {["useful", "insufficient"].map((value) => (
                <button
                  type="button"
                  key={value}
                  disabled={busy}
                  aria-pressed={item.review?.value === value}
                  onClick={() =>
                    review(
                      item.review_key,
                      item.review?.value === value ? null : value,
                    )
                  }
                >
                  {value === "useful" ? "Useful" : "Insufficient"}
                </button>
              ))}
              {item.review && (
                <small>
                  Reviewed {stamp(item.review.at)} · Select again to clear
                </small>
              )}
            </div>
            {item.conflicts.length > 0 && (
              <small className="warning">
                Differs from project settings · {item.conflicts.join(", ")}
              </small>
            )}
          </article>
        );
      })}
    </section>
  );
}

export function WorkingContext({ chat }: { chat: Chat }) {
  if (!chat.context || !chat.plan) return null;
  const { inputs } = chat.plan;
  const { route, origins, characters, limit, prior_messages, revision } =
    chat.context;
  return (
    <details
      className="workingContext"
      onToggle={(e) => {
        if (e.currentTarget.open)
          e.currentTarget.scrollIntoView({ block: "nearest" });
      }}
    >
      <summary>How this plan was prepared</summary>
      <p>
        {route.name} · {route.reason}
      </p>
      <dl>
        {Object.entries(origins).map(([k, origin]) => (
          <div key={k}>
            <dt>{k.replace("_", " ")}</dt>
            <dd>
              {typeof inputs[k] === "string" ? inputs[k] : ""}{" "}
              <small>· {origin}</small>
            </dd>
          </div>
        ))}
      </dl>
      <small>
        {characters.toLocaleString()} of {limit.toLocaleString()} characters ·{" "}
        {route.policy} · project revision {revision}
      </small>
      <p>
        {prior_messages > 0
          ? "The planner used the latest structured fields. All " +
            prior_messages +
            " earlier messages remain available in this chat."
          : "Only selected context and your request informed this draft."}{" "}
        No external tools ran.
      </p>
    </details>
  );
}
