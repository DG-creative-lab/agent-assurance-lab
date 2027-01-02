import { useWorkspaceAccess } from "./shared/access";
import type {
  Collection,
  HistoryProps,
  Read,
  lookup,
} from "./features/sources/contracts";
import { useState, useRef } from "react";
import { ArrowRight, Check, Clock, Database } from "lucide-react";
import { Tess } from "./Identity";
import "./acquisition.css";

const labels = {
  store: ["Shopify domain", "merchant.myshopify.com"],
  handle: ["Product handle", "decaf-pods"],
  variant_id: ["Variant ID", "123456789"],
  sku: ["Intended SKU", "DECAF-10"],
};
const actions = {
  clarify: "Identify the variant",
  hold: "Review needed",
  request: "Request evidence",
  reuse: "Use existing evidence",
  preview: "Preview only",
  read: "Review one public read",
};
const statuses = {
  observed: "Variant captured",
  pending: "Outcome pending",
  discarded: "Result discarded",
  failed: "Check failed",
  denied: "Access denied",
  unknown: "Outcome unknown",
  timed_out: "Request timed out",
  unavailable: "Listing unavailable",
};

function scope(target: Collection["plan"]["target"]) {
  return [
    target.store,
    target.handle,
    "Variant " + target.variant_id,
    target.country,
    target.currency,
    "SKU " + target.sku,
  ].join(" · ");
}

function finding(row: Collection) {
  const { offer, check } = row;
  if (!offer || !check)
    return [
      row.reason ||
        "Wait for the request to finish. Reload to see an updated receipt.",
    ];
  return [
    [
      offer.title,
      offer.currency + " " + offer.price,
      offer.available ? "Available" : "Unavailable",
    ].join(" · "),
    Object.entries(offer.options)
      .map(([name, value]) => name + " · " + value)
      .join(" / "),
    !check.same_day
      ? "Different dates. This listing cannot establish the original offer."
      : check.meets === null
        ? "Same date. Suitability remains unresolved."
        : check.meets
          ? "Same date. The recorded checks pass."
          : "Same date. A recorded check failed.",
    "Snapshot taken " +
      offer.retrieved +
      ". Verify the exact time and what the shopper opened.",
  ].filter(Boolean);
}

export function exportChecks(rows: Collection[]) {
  return rows.flatMap((row) => [
    "",
    "Merchant check · " + statuses[row.status],
    scope(row.plan.target),
    "Approved " + row.approved + " · " + row.id,
    ...finding(row),
    ...(row.source_revision ? ["Source revision " + row.source_revision] : []),
  ]);
}

function Receipt({
  row,
  close,
  busy,
}: {
  row: Collection;
  close?: () => void;
  busy: boolean;
}) {
  return (
    <article className="merchant-receipt">
      <strong>
        {row.offer ? <Check /> : <Clock />}
        {statuses[row.status]}
      </strong>
      {finding(row).map((line, i) => (
        <p key={i}>{line}</p>
      ))}
      <details>
        <summary>Request receipt</summary>
        <p>{scope(row.plan.target)}</p>
        <p>
          Approved {row.approved} · {row.actor}
        </p>
        <p>
          One read authorised · No paid calls ·{" "}
          {row.elapsed_ms == null ? "Duration unknown" : row.elapsed_ms + " ms"}
        </p>
        <p>Request {row.id}</p>
        {row.source_revision && <p>Source revision {row.source_revision}</p>}
        {close && row.status === "pending" && (
          <button disabled={busy} type="button" onClick={close}>
            Close interrupted request as unknown
          </button>
        )}
      </details>
    </article>
  );
}

export function NextObservation({
  report,
  revision,
  api,
  change,
  rows,
}: {
  report: { key: string; corrected?: boolean };
  revision: number;
  api: Read;
  change: (
    action: "approve-acquisition" | "close-acquisition",
    fields: Record<string, unknown>,
  ) => Promise<unknown>;
  rows: Collection[];
}) {
  const hosted = !!useWorkspaceAccess();
  const inFlight = useRef(false);
  const [plan, setPlan] = useState<Awaited<
      ReturnType<typeof lookup.parse>
    > | null>(null),
    [goal, setGoal] = useState("original"),
    [busy, setBusy] = useState<"" | "thinking" | "searching">(""),
    [error, setError] = useState("");
  async function review(next: string, details = {}) {
    setError("");
    setBusy("thinking");
    setGoal(next);
    try {
      setPlan(
        await api("plan-acquisition", {
          revision,
          artefact: report.key,
          goal: next,
          details,
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unavailable");
    } finally {
      setBusy("");
      inFlight.current = false;
    }
  }
  async function execute(
    action: "approve-acquisition" | "close-acquisition",
    fields: Record<string, unknown>,
  ) {
    if (inFlight.current) return;
    inFlight.current = true;
    setError("");
    setBusy("searching");
    try {
      await change(action, fields);
      setPlan(null);
    } catch (e) {
      setError(
        (e instanceof Error ? e.message : "Unavailable") +
          " Reload the project to check the receipt before trying again.",
      );
      setPlan(null);
    } finally {
      setBusy("");
      inFlight.current = false;
    }
  }
  const pending = rows.some((row) => row.status === "pending");
  return (
    <section className="next-observation" aria-label="Next observation">
      <h3>
        <Tess phase={busy || "ready"} /> Next observation
      </h3>
      <div aria-live="polite">
        {rows
          .slice()
          .reverse()
          .map((row) => (
            <Receipt
              key={row.id}
              row={row}
              busy={!!busy}
              close={
                hosted
                  ? undefined
                  : () => execute("close-acquisition", { id: row.id })
              }
            />
          ))}
        {busy === "searching" && <p>Checking the approved request…</p>}
        {error && <p role="alert">{error}</p>}
      </div>
      {!hosted &&
        !pending &&
        !report.corrected &&
        (!plan ? (
          <>
            {!rows.length && (
              <p>
                See what could verify this offer. Tess checks the saved evidence
                first.
              </p>
            )}
            <button
              className="primary"
              disabled={!!busy}
              onClick={() => review("original")}
            >
              Review next step <ArrowRight />
            </button>
          </>
        ) : (
          <div className="lookup-plan">
            <strong>{actions[plan.action]}</strong>
            <p>{plan.reason}</p>
            {plan.allow_current && (
              <button disabled={!!busy} onClick={() => review("current")}>
                Check today’s listing separately <ArrowRight />
              </button>
            )}
            {plan.missing && (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  review(
                    goal,
                    Object.fromEntries(new FormData(e.currentTarget)),
                  );
                }}
              >
                {plan.missing.map((name) => (
                  <label key={name}>
                    {labels[name][0]}
                    <input
                      name={name}
                      placeholder={labels[name][1]}
                      required
                      autoComplete="off"
                    />
                  </label>
                ))}
                <button className="primary" disabled={!!busy}>
                  Preview request <ArrowRight />
                </button>
              </form>
            )}
            {plan.target && (
              <>
                <p className="lookup-target">{scope(plan.target)}</p>
                {goal === "current" && (
                  <p>
                    Today’s catalogue only. The original terms remain a separate
                    question.
                  </p>
                )}
                <p>
                  Shopify receives the product handle and country at the store
                  shown. Tess checks the variant, SKU and currency locally. No
                  chat, shopper question or API key is sent.
                </p>
                <p>
                  One public read · No paid calls ·{" "}
                  {plan.socket_timeout_seconds}s socket timeout · No retries
                </p>
              </>
            )}
            {plan.id && (
              <>
                <p>
                  Approve only if you have permission to check this public
                  listing. This preview expires in five minutes.
                </p>
                <button
                  className="accent"
                  disabled={!!busy}
                  onClick={() =>
                    execute("approve-acquisition", {
                      id: plan.id,
                      approve: true,
                    })
                  }
                >
                  Approve one read <ArrowRight />
                </button>
              </>
            )}
            <button
              className="bare"
              disabled={!!busy}
              onClick={() => {
                setPlan(null);
                setError("");
              }}
            >
              {plan.id ? "Cancel" : "Back"}
            </button>
          </div>
        ))}
    </section>
  );
}

export function CollectionReceipts({ state, openItem }: HistoryProps) {
  if (!state.collections?.length) return null;
  const items = new Map(state.artefacts.map((a) => [a.id, a]));
  return (
    <details className="merchant-history">
      <summary>Merchant checks ({state.collections.length})</summary>
      <p>Separate from shopper answers and research assignments.</p>
      {state.collections
        .slice()
        .reverse()
        .map((row) => (
          <div className="source" key={row.id}>
            <div>
              <h3>
                <Database /> {statuses[row.status]}
              </h3>
              <p>{scope(row.plan.target)}</p>
              <p>{row.approved}</p>
            </div>
            <button
              onClick={() => {
                const item = items.get(row.artefact);
                if (item) openItem(item);
              }}
            >
              View receipt
            </button>
          </div>
        ))}
    </details>
  );
}
