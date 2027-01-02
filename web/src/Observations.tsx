import { useWorkspaceAccess } from "./shared/access";
import type { Attempt, HistoryProps, Link } from "./features/sources/contracts";
import { coverage, origins, provenance } from "./observationHistory";

const statuses = {
  observed: "Answer captured",
  unavailable: "Unavailable",
  denied: "Access denied",
  timed_out: "Timed out",
  failed: "Failed",
};

export function Permission({
  merchant = false,
  initial,
}: {
  merchant?: boolean;
  initial?: string;
}) {
  return (
    <label>
      {merchant ? "Merchant file use" : "Use in this project"}
      <select
        name={merchant ? "merchant_permission" : "permission"}
        defaultValue={initial === "unknown" ? "" : initial || ""}
      >
        <option value="">Unconfirmed</option>
        <option value="public">Public source</option>
        <option value="authorised">Authorised for review</option>
      </select>
    </label>
  );
}

export function Acquisition({
  event,
  retry,
  manual,
  status,
  result,
  origin,
  classify,
  attempt,
}: {
  event?: Attempt;
  retry?: boolean;
  manual: boolean;
  status: string;
  result: (s: string) => void;
  origin: string;
  classify: (s: string) => void;
  attempt: string;
}) {
  return (
    <>
      {event && (
        <p>
          {retry ? "Retry" : "Correction"} of {event.id}. The original stays in
          Sources.
        </p>
      )}
      <div className="pair">
        <label>
          Collection result
          <select
            disabled={!!event && !retry && event.kind !== "manual"}
            value={status}
            onChange={(e) => result(e.target.value)}
          >
            {Object.entries(statuses).map(([id, label]) => (
              <option key={id} value={id}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          Origin
          <select
            value={origin}
            disabled={retry}
            onChange={(e) => classify(e.target.value)}
          >
            {Object.entries(origins)
              .filter(([id]) => manual || id !== "shopper")
              .map(([id, label]) => (
                <option key={id} value={id}>
                  {label}
                </option>
              ))}
          </select>
        </label>
      </div>
      <Permission initial={event?.permission} />
      <details>
        <summary>Sampling and attempt ID</summary>
        <p>
          Reuse the ID to reimport one attempt. A fresh ID starts a separate
          repetition. Provider exports use their run ID automatically.
        </p>
        {(manual || (event && !retry)) && (
          <label>
            Attempt ID
            <input
              name="attempt"
              defaultValue={attempt}
              pattern="[A-Za-z0-9_\-]{1,96}"
              maxLength={96}
              required
            />
          </label>
        )}
        {!retry && (
          <>
            <div className="pair">
              <label>
                Prompt family
                <input
                  name="prompt_family"
                  maxLength={300}
                  defaultValue={event?.prompt_family}
                />
              </label>
              <label>
                Repetition
                <input
                  name="repetition"
                  type="number"
                  min="1"
                  max="1000000"
                  defaultValue={event?.repetition || 1}
                />
              </label>
            </div>
            {Object.entries({
              frame: "Sampling frame",
              inclusion_rule: "Inclusion rule",
              limitations: "Known gaps or selection bias",
              locale: "Locale",
              session: "Session conditions",
            }).map(([name, label]) => (
              <label key={name}>
                {label}
                <input
                  name={name}
                  maxLength={300}
                  defaultValue={String(event?.[name] ?? "")}
                />
              </label>
            ))}
          </>
        )}
      </details>
    </>
  );
}

export function ObservationHistory({
  state,
  openItem,
  link,
}: HistoryProps & { link: Link }) {
  const access = useWorkspaceAccess();
  const events = state.observations || [];
  const { latest, corrected, shoppers, probes, missing, unknown, attempts } =
    coverage(events);
  const old = state.artefacts.filter(
    (a) => a.kind === "investigation" && !a.data.acquisition,
  ).length;
  if (!events.length && !old) return null;
  const artefacts = new Map(state.artefacts.map((a) => [a.id, a]));
  return (
    <section className="history">
      <h2>Collection history</h2>
      <p>
        {latest.size} {latest.size === 1 ? "assignment" : "assignments"} ·{" "}
        {attempts} {attempts === 1 ? "attempt" : "attempts"} · {missing} without
        an answer
      </p>
      <p>
        Captured answers by origin · {shoppers} shopper · {probes} research ·{" "}
        {unknown} unknown
      </p>
      {old > 0 && (
        <p>
          {old} earlier briefs have unknown origin and are outside these counts.
        </p>
      )}
      <details open>
        <summary>All records ({events.length})</summary>
        {[...events].reverse().map((row) => {
          const item = row.artefact && artefacts.get(row.artefact);
          return (
            <article key={row.id} className="source">
              <div>
                <h3>
                  {statuses[row.status]} · {row.surface}
                </h3>
                <p>{row.question}</p>
                <p>
                  {row.market} · {row.captured} ·{" "}
                  {provenance(row, corrected.has(row.id))}
                </p>
                {row.reason && <p>{row.reason}</p>}
                <details>
                  <summary>Collection details</summary>
                  {Object.entries({
                    Attempt: row.id,
                    Assignment: row.assignment,
                    Repetition: row.repetition,
                    "Retry of": row.retry_of,
                    Corrects: row.correction_of,
                    Family: row.prompt_family,
                    Frame: row.frame,
                    Selection: row.inclusion_rule,
                    Gaps: row.limitations,
                    Locale: row.locale,
                    Session: row.session,
                    Collector: row.collector,
                    Recorded: row.recorded,
                    Source: row.kind,
                    Reference: row.reference,
                    "Source time": row.source_time,
                    "Merchant revision": row.merchant?.revision,
                  }).map(([name, value]) =>
                    value ? (
                      <p key={name}>
                        {name} · {value}
                      </p>
                    ) : null,
                  )}
                </details>
              </div>
              <div className="history-actions">
                {item && (
                  <button onClick={() => openItem(item)}>Open brief</button>
                )}
                {access?.upload !== false &&
                  !row.probe &&
                  latest.get(row.assignment) === row && (
                    <>
                      {!item && (
                        <button onClick={() => link(row, true)}>Retry</button>
                      )}
                      <button onClick={() => link(row, false)}>Correct</button>
                    </>
                  )}
              </div>
            </article>
          );
        })}
      </details>
    </section>
  );
}
