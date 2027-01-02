import { useWorkspaceAccess } from "./shared/access";
import {
  previewRead,
  type ReviewProps,
  type PreviewProps,
  type Preview,
} from "./features/evidence/contracts";
import { useRef, useState } from "react";
import { readerVersion } from "./readerVersions";

export const outcomes: Record<string, string> = {
  ask: "Ask the shopper",
  clarify: "Clarify the claim",
  scope: "Check the variant",
  inspect: "Inspect meaning",
  collect: "More evidence needed",
  review: "Reviewer needed",
  supports: "Supported",
  contradicts: "Contradicted",
  insufficient: "Insufficient",
};

export function Trace({
  sources,
  steps,
  calls,
}: {
  sources: { file: string; source: string; passage?: string; cited: boolean }[];
  steps: {
    action: string;
    assessment?: {
      quote?: string | null;
      verdict: string;
      message?: string;
    } | null;
    reason?: string | null;
  }[];
  calls?: { elapsed_ms: number }[];
}) {
  return steps.map((step, i) => {
    const s = sources[i];
    if (!s) return <p key={i}>Source unavailable</p>;
    return (
      <div className="evidence-step" key={s.file}>
        <small>
          {i + 1} ·{" "}
          {i
            ? step.action === "challenge"
              ? "Check for exceptions"
              : "Fill a gap"
            : "First read"}
          {" · "}
          {s.cited ? "Cited page" : "Additional source"}
          {calls?.[i] && " · " + (calls[i].elapsed_ms / 1000).toFixed(2) + " s"}
        </small>
        <a href={s.source} target="_blank" rel="noreferrer">
          {s.source}
        </a>
        {s.passage && <p>{s.passage}</p>}
        <strong>{outcomes[step.assessment?.verdict ?? ""] || "Failed"}</strong>
        {step.assessment?.quote && (
          <blockquote>{step.assessment.quote}</blockquote>
        )}
        <p>{step.assessment?.message || step.reason}</p>
      </div>
    );
  });
}

export function Investigate({
  api,
  change,
  report,
  revision,
  claim,
  suggested,
}: PreviewProps & { claim: string; suggested: string }) {
  const hosted = !!useWorkspaceAccess();
  const [product, setProduct] = useState<string | null>(null);
  const [plan, preview] = useState<
    (Preview["plan-evidence"] & { revision: number }) | null
  >(null);
  const [busy, wait] = useState(false);
  const [error, fail] = useState("");
  const key = useRef<HTMLInputElement>(null);
  const scope = product ?? suggested;
  const valid =
    plan &&
    plan.revision === revision &&
    plan.claim === claim.trim() &&
    plan.product === scope.trim();
  async function check(engine: "literal" | "terra" | null) {
    wait(true);
    fail("");
    try {
      if (engine) {
        const reply = await previewRead(api, "plan-evidence", {
          revision,
          artefact: report.key,
          engine,
          selection: { claim, product: scope },
        });
        preview({ ...reply, revision });
      } else {
        if (!plan) return;
        let headers;
        if (plan.funding === "own_key") {
          if (!key.current) return;
          headers = {
            "X-Model-Route": "openai",
            Authorization: "Bearer " + key.current.value.trim(),
          };
          key.current.value = "";
        }
        await change(
          "approve-evidence",
          { id: plan.id, approve: true },
          headers,
        );
        preview(null);
        requestAnimationFrame(() =>
          document
            .querySelector(".evidence-run")
            ?.scrollIntoView({ block: "center" }),
        );
      }
    } catch (e) {
      preview(null);
      fail(e instanceof Error ? e.message : "Unavailable");
    } finally {
      wait(false);
    }
  }
  return (
    <details className="source-search">
      <summary>Investigate across sources</summary>
      <p>
        Tess looks for saved pages for this product and market. She checks a
        second passage for missing facts or exceptions when available. Save your
        own review first for a blind comparison.
      </p>
      <label>
        Exact product name for this investigation
        <input
          maxLength={240}
          value={scope}
          onChange={(e) => {
            setProduct(e.target.value);
            preview(null);
          }}
          placeholder="Exact product name from a web capture"
        />
      </label>
      <p>
        Leave blank if the shopper needs to identify the product or machine.
      </p>
      {!valid ? (
        <div className="probe-actions">
          <button
            disabled={busy || !claim.trim()}
            type="button"
            onClick={() => check("literal")}
          >
            Preview local investigation
          </button>
          {!hosted && (
            <button
              disabled={busy || !claim.trim()}
              type="button"
              onClick={() => check("terra")}
            >
              Preview Terra investigation
            </button>
          )}
        </div>
      ) : (
        <>
          <strong>{plan.claim}</strong>
          <small>
            {plan.product || "Unspecified product"} · {plan.market}
          </small>
          {plan.evidence.sources.map((s) => (
            <div key={s.file}>
              <small>
                {s.cited ? "Cited page" : "Additional project source"} ·{" "}
                {s.captured}
              </small>
              <a href={s.source} target="_blank" rel="noreferrer">
                {s.source}
              </a>
              <blockquote>{s.passage}</blockquote>
            </div>
          ))}
          {plan.remaining > 0 && (
            <p>
              {plan.remaining} further passages exceed the limit. A reviewer
              will need to check them.
            </p>
          )}
          {!plan.sources.length && (
            <p>
              {plan.product
                ? "No eligible passage found."
                : "Tess will ask for the missing detail."}
            </p>
          )}
          <p>
            {plan.model
              ? plan.model +
                " · " +
                (plan.funding === "own_key"
                  ? "Your key"
                  : "Personal workspace") +
                " · Up to " +
                plan.sources.length +
                " billable OpenAI request(s). Each sends one displayed passage, its date, product, market and claim. Confirm permission to share these details."
              : "Offline · No provider request"}
          </p>
          {plan.tool && <small>{readerVersion(plan)}</small>}
          {plan.funding === "own_key" && (
            <label>
              OpenAI key for this investigation
              <input type="password" autoComplete="off" ref={key} />
            </label>
          )}
          <div className="probe-actions">
            <button type="button" disabled={busy} onClick={() => preview(null)}>
              Cancel
            </button>
            <button type="button" disabled={busy} onClick={() => check(null)}>
              {busy
                ? "Investigating…"
                : plan.model
                  ? "Approve Terra investigation"
                  : "Run local investigation"}
            </button>
          </div>
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </details>
  );
}

export function Investigations({
  report,
  change,
}: Pick<ReviewProps, "report" | "change">) {
  const access = useWorkspaceAccess();
  const [error, fail] = useState("");
  if (!report.runs?.length) return null;
  return (
    <section aria-label="Evidence investigations">
      <h4>Evidence investigations</h4>
      {report.runs.map(
        (
          {
            id,
            actor,
            plan,
            decision,
            steps,
            usage,
            status,
            reason,
            elapsed_ms,
            approved,
          },
          i,
        ) => (
          <details key={id} className="judgment evidence-run" open={i === 0}>
            <summary>
              {outcomes[decision?.action ?? ""] || status} ·{" "}
              {approved.slice(0, 10)}
            </summary>
            <p>“{plan.claim}”</p>
            <small>
              {plan.product || "Scope unknown"} · {plan.market} ·{" "}
              {plan.model || "Offline"} · {usage?.requests ?? "—"} requests ·{" "}
              {elapsed_ms ?? "—"} ms
            </small>
            {plan.sources.length > 0 && <small>{readerVersion(plan)}</small>}
            <p>{decision?.reason || reason}</p>
            <Trace sources={plan.sources} steps={steps || []} />
            <small>
              Recorded at approval. Check current dates and terms before relying
              on this result.
            </small>
            {status === "pending" &&
              (!access || (access.validate && actor === access.actor)) && (
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      await change("close-evidence", { id });
                      fail("");
                    } catch (e) {
                      fail(e instanceof Error ? e.message : "Unavailable");
                    }
                  }}
                >
                  Close interrupted investigation
                </button>
              )}
          </details>
        ),
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
