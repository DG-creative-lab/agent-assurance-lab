import type { Attempt } from "./features/sources/contracts";
export function coverage<
  T extends Pick<
    Attempt,
    "id" | "assignment" | "origin" | "status" | "correction_of"
  >,
>(events: T[] = []) {
  const latest = new Map<string, T>();
  const corrected = new Set<string>();
  for (const row of events) {
    latest.set(row.assignment, row);
    if (row.correction_of) corrected.add(row.correction_of);
  }
  const answers = [...latest.values()].filter(
    (row) => row.status === "observed",
  );
  const unknown = answers.filter((row) => row.origin === "unknown").length;
  const probes = answers.filter(
    (row) => row.origin === "research_probe",
  ).length;
  return {
    latest,
    corrected,
    probes,
    unknown,
    shoppers: answers.length - probes - unknown,
    missing: latest.size - answers.length,
    attempts: events.length - corrected.size,
  };
}

export const origins = {
  unknown: "Unknown origin",
  shopper: "Shopper interaction",
  research_probe: "Research probe",
};

export function provenance(
  event:
    | Pick<
        Attempt,
        "origin" | "permission" | "merchant" | "correction_of" | "retry_of"
      >
    | null
    | undefined,
  corrected = false,
) {
  if (!event) return origins.unknown;
  const merchant = event.merchant;
  return [
    corrected && "Superseded · historical record",
    origins[event.origin],
    event.permission === "unknown"
      ? "Permission unconfirmed"
      : event.permission + " for review",
    event.correction_of && "Correction",
    event.retry_of && "Retry",
    merchant &&
      (merchant.same_day
        ? "Same-day merchant snapshot"
        : "Different dates · earlier offer unresolved"),
    merchant &&
      !merchant.variant_confirmed &&
      "Intended variant ID unconfirmed",
    merchant?.permission === "unknown" && "Merchant permission unconfirmed",
  ]
    .filter(Boolean)
    .join(" · ");
}
