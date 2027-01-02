import { useWorkspaceAccess } from "./shared/access";
import type { EvidenceState, Reading } from "./features/evidence/contracts";
import type { Artefact } from "./features/chat/contracts";
import {
  previewRead,
  type ReviewProps,
  type PreviewProps,
  type Preview,
} from "./features/evidence/contracts";
import { useRef, useState } from "react";
import {
  readerGroups,
  readerVersion,
  readerHealth,
  tokenCount,
} from "./readerVersions";
import { ArrowRight, ScanText } from "lucide-react";

const decisions = {
  supports: "Supports",
  contradicts: "Contradicts",
  insufficient: "Insufficient evidence",
};
const labels: Record<string, string> = {
  agrees: "Agrees with earlier review",
  disagrees: "Disagrees with earlier review",
  unreviewed: "No analyst review",
  later_review: "Analyst reviewed later",
  conflict: "Earlier reviews conflict",
  repeat: "Repeat check",
  historical: "Historical source",
  pending: "Unfinished",
  unknown: "Outcome unknown",
  failed: "Check failed",
  discarded: "Source changed",
};

export function Reader({
  selection,
  report,
  api,
  change,
  revision,
}: PreviewProps & {
  selection: { claim: string; file: string; citation: string };
}) {
  const hosted = !!useWorkspaceAccess();
  const [plan, preview] = useState<
      (Preview["plan-reader"] & { revision: number }) | null
    >(null),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const key = useRef<HTMLInputElement>(null);
  const valid =
    plan &&
    plan.claim === selection.claim.trim() &&
    plan.file === selection.file &&
    plan.citation === selection.citation &&
    plan.revision === revision;
  async function check(engine: "literal" | "terra" | null) {
    fail("");
    wait(true);
    try {
      if (engine) {
        const reply = await previewRead(api, "plan-reader", {
          revision,
          artefact: report.key,
          selection,
          engine,
        });
        preview({ ...reply, revision });
      } else {
        if (!plan) return;
        let headers;
        if (plan.funding === "own_key") {
          if (!key.current) return;
          const token = key.current.value.trim();
          key.current.value = "";
          headers = {
            "X-Model-Route": "openai",
            Authorization: "Bearer " + token,
          };
        }
        await change("approve-reader", { id: plan.id, approve: true }, headers);
        preview(null);
        requestAnimationFrame(() =>
          document
            .querySelector(".readings")
            ?.scrollIntoView({ block: "center" }),
        );
      }
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unavailable");
      preview(null);
    } finally {
      wait(false);
    }
  }
  return (
    <div className="reader">
      <h4>
        <ScanText size={17} /> Independent check
      </h4>
      {!valid ? (
        <>
          <p>
            Select a claim above. The reader uses the full saved passage,
            without your quote or assessment.{" "}
            {!hosted && "For a blind comparison, save your review first."}
          </p>
          <div className="probe-actions">
            <button
              type="button"
              disabled={busy || !selection.claim.trim()}
              onClick={() => check("literal")}
            >
              Preview offline check
            </button>
            {!hosted && (
              <button
                type="button"
                disabled={busy || !selection.claim.trim()}
                onClick={() => check("terra")}
              >
                Preview Terra check
              </button>
            )}
          </div>
        </>
      ) : (
        <>
          <p>
            {plan.model
              ? plan.model +
                " · One billable OpenAI request · " +
                (plan.funding === "personal"
                  ? "Personal workspace"
                  : "Your key")
              : "Literal match · Offline · No provider request"}
          </p>
          <small>{readerVersion(plan)}</small>
          <strong>{plan.evidence.claim}</strong>
          <small>
            {plan.evidence.product} · {plan.evidence.market} ·{" "}
            {plan.evidence.captured}
          </small>
          <blockquote>{plan.evidence.passage}</blockquote>
          {plan.model && (
            <p>
              Only the displayed claim, product, country, date and passage go to
              OpenAI. Confirm you have permission to send this material.
            </p>
          )}
          {plan.funding === "own_key" && (
            <label>
              OpenAI key for this check
              <input ref={key} type="password" autoComplete="off" />
            </label>
          )}
          <div className="probe-actions">
            <button type="button" disabled={busy} onClick={() => preview(null)}>
              Cancel
            </button>
            <button type="button" disabled={busy} onClick={() => check(null)}>
              {busy
                ? "Checking…"
                : plan.model
                  ? "Approve one Terra check"
                  : "Run offline check"}
            </button>
          </div>
        </>
      )}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

export function Readings({
  report,
  change,
}: Pick<ReviewProps, "report" | "change">) {
  const access = useWorkspaceAccess();
  const [error, fail] = useState("");
  const rows = report.readings || [];
  if (!rows.length) return null;
  return (
    <section className="readings" aria-label="Independent checks">
      <h4>Independent checks</h4>
      {rows.map(
        ({
          id,
          actor,
          plan,
          assessment,
          status,
          reason,
          comparison,
          usage,
          elapsed_ms,
          approved,
        }) => (
          <div className="judgment" key={id}>
            <strong>
              {assessment ? decisions[assessment.verdict] : labels[status]}
            </strong>
            <p>“{plan.claim}”</p>
            {assessment?.quote && <blockquote>{assessment.quote}</blockquote>}
            <p>{assessment?.message || reason}</p>
            {assessment && <small>{labels[comparison ?? ""]}</small>}
            <details>
              <summary>
                {plan.model || "Literal match"} · {approved.slice(0, 10)}
              </summary>
              <small>
                {plan.product} · {plan.market} · Captured {plan.captured}
              </small>
              <small>{plan.citation}</small>
              <small>{readerVersion(plan)}</small>
              <small>
                {plan.policy} · {plan.funding} · {elapsed_ms ?? "—"} ms ·{" "}
                {usage?.requests ?? "—"} requests
              </small>
              {plan.model && usage && usage.requests > 0 && (
                <small>
                  {tokenCount(usage.input_tokens) ?? "unknown"} input ·{" "}
                  {tokenCount(usage.output_tokens) ?? "unknown"} output tokens
                </small>
              )}
            </details>
            {status === "pending" &&
              (!access || (access.validate && actor === access.actor)) && (
                <button
                  type="button"
                  onClick={async () => {
                    try {
                      await change("close-reader", { id });
                      fail("");
                    } catch (e) {
                      fail(e instanceof Error ? e.message : "Unavailable");
                    }
                  }}
                >
                  Close interrupted check
                </button>
              )}
          </div>
        ),
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}

export function ReaderHistory({
  state,
  openItem,
}: {
  state: EvidenceState;
  openItem: (item: Artefact) => void;
}) {
  const rows = state.citation_checks || [];
  if (!rows.length) return null;
  const status = (r: Reading) => state.reader_comparisons?.[r.id] ?? r.status;
  return (
    <section className="quality">
      <h2>Independent evidence checks</h2>
      <p>
        Only prior, consistent analyst reviews of the same claim and source
        count toward agreement. Repeated checks and historical sources stay
        separate.
      </p>
      {[...readerGroups(rows)].map(([id, group]) => {
        if (!group[0] || !state.reader_limits) return null;
        const { plan } = group[0];
        const health = readerHealth(group, state.reader_limits);
        const same = group.filter((r) => status(r) === "agrees").length;
        const different = group.filter((r) => status(r) === "disagrees").length;
        return (
          <p key={id}>
            <strong>{plan.model || "Literal match"}</strong> ·{" "}
            {same + different
              ? same + " of " + (same + different) + " agree"
              : "No eligible comparisons"}{" "}
            · {group.length} {group.length === 1 ? "check" : "checks"}
            <small>
              {plan.policy} · {readerVersion(plan)}
            </small>
            {plan.skill && (
              <small>
                Project p95{" "}
                {health.p95 == null ? "unknown" : health.p95 + " ms"} · Mean
                tokens{" "}
                {health.mean == null ? "unknown" : Math.round(health.mean)} ·
                Unsuccessful {health.failures}
                {(health.inspect || different > 0) &&
                  " · Inspect this revision before further use."}
              </small>
            )}
          </p>
        );
      })}
      <details>
        <summary>Check history</summary>
        {[...rows].reverse().map((row) => (
          <div key={row.id} className="judgment">
            <small>
              {row.plan.model || "Literal match"} · {readerVersion(row.plan)} ·{" "}
              {labels[status(row)]}
            </small>
            <p>{row.plan.claim}</p>
            <button
              onClick={() => {
                const item = state.artefacts.find((a) => a.id === row.artefact);
                if (item) openItem(item);
              }}
            >
              Open evidence <ArrowRight size={15} />
            </button>
          </div>
        ))}
      </details>
    </section>
  );
}
