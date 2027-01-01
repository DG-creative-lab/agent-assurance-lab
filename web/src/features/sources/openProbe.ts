import type { Execute, ProbeRow, HistoryProps } from "./contracts";
type Navigation = {
  change: (
    action: "approve-probe",
    body: { id: string; approve: true },
    headers?: Record<string, string>,
  ) => Promise<{ state: HistoryProps["state"]; receipt: ProbeRow }>;
  published: boolean;
  close: () => void;
  select: (index: number) => void;
  setChat: (chat: string) => void;
  go: (view: "case" | "sources") => void;
};
export function openProbe({
  change,
  published,
  close,
  select,
  setChat,
  go,
}: Navigation): Execute {
  return async (id, headers) => {
    const { state, receipt } = await change(
      "approve-probe",
      { id, approve: true },
      headers,
    );
    close();
    const briefs = state.artefacts.filter((a) => a.kind === "investigation");
    const pos = briefs.findIndex((item) => item.id === receipt.artefact);
    const item = briefs[pos];
    if (!item || receipt.id !== id || receipt.status !== "observed")
      return go("sources");
    select(pos + Number(published));
    setChat(item.chat);
    go("case");
  };
}
