import { useDrawer } from "../shared/useDrawer";
import {
  Brief,
  Evidence,
  Retest,
  exportBrief,
  addNote,
} from "../features/evidence/Brief";
import { openProbe } from "../features/sources/openProbe";
import { canPrepare } from "../shared/access";
import { Import, Sources } from "../features/sources/Sources";
import LabBoundary from "./LabBoundary";
import { lazy, Activity } from "react";
// Fetch only the view code alongside project discovery for a direct bookmark.
// Authorised catalogue and recording reads still wait for the scoped workspace.
const loadLab = () => import("../EvaluationLab");
const LazyLab = lazy(loadLab);
let bookmarkedLab: typeof import("../EvaluationLab").default | undefined;
if (location.hash.startsWith("#lab/")) {
  loadLab()
    .then((module) => {
      bookmarkedLab = module.default;
    })
    .catch(() => {
      // Let the route boundary present the failed import once the workspace opens.
    });
}
import { ProbeDialog } from "../Probes";
import { NextObservation } from "../Acquisition";
import { coverage } from "../observationHistory";
import Learning from "../Learning";
import { useState } from "react";
import type { LibraryProps } from "../features/chat/Library";
import type { ChatRequest, Artefact, Draft } from "../features/chat/contracts";
import type { ModelRoute } from "../Connection";
import type { WorkspaceProps } from "./Workspace";
import type { Opened, Client, Mutation } from "./contracts";
import type { Report } from "../features/evidence/contracts";
import type {
  Attempt,
  ProbeInput,
  Submission,
} from "../features/sources/contracts";
import type { Prefill } from "../features/sources/Sources";
type Modal =
  | { probe: ProbeInput }
  | {
      probe?: never;
      kind: string;
      retest?: Report | null;
      proposed?: Prefill;
      event?: Attempt;
      retry?: boolean;
    };
type Props = WorkspaceProps &
  Opened & {
    initialChat: string | null;
    api: Client;
    sendMessage: (
      chat: string | null,
      data: ChatRequest & { engine: ModelRoute },
    ) => Promise<string | null>;
    apply: (state: Opened["state"]) => void;
  };
import {
  ArrowDown,
  ArrowRight,
  FolderOpen,
  FolderPlus,
  Database,
  Download,
  FileText,
  FlaskConical,
  Shapes,
  MessageSquareText,
  Monitor,
  Plus,
  ShoppingBag,
  Workflow,
} from "lucide-react";
import "../style.css";
import { ProjectView, EditDialog } from "../Project";

import Planner from "../Planner";

import { Tess } from "../Identity";

import "../identity.css";

import { newProject as createProject } from "./contracts";
import { draftKey, useNavigation } from "./navigation";
import { save, fileData } from "../shared/format";
function projectCases(
  state: Opened["state"],
  published: boolean,
  standalone: boolean,
  workspace: Opened["workspace"],
) {
  const { corrected } = coverage(state.observations);
  const cases: Report[] = state.artefacts
    .filter((x) => x.kind === "investigation")
    .map((a) => ({
      ...a.data,
      key: a.id,
      parent: a.parent,
      chat: a.chat,
      corrected: !!a.data.acquisition && corrected.has(a.data.acquisition.id),
      quality: standalone ? undefined : state.quality?.[a.id],
      runs: (state.evidence_runs || [])
        .filter((v) => v.artefact === a.id)
        .reverse(),
      readings: (state.citation_checks || [])
        .filter((v) => v.artefact === a.id)
        .reverse()
        .map((v) => ({ ...v, comparison: state.reader_comparisons?.[v.id] })),
      reviews: (state.citation_reviews || []).filter(
        (v) => v.artefact === a.id,
      ),
      receipts: (state.collections || []).filter(
        (row) => row.artefact === a.id,
      ),
    }));
  if (published && workspace.case)
    cases.unshift({
      ...workspace.case,
      key: "published",
      receipts: [],
      runs: [],
      readings: [],
      reviews: [],
    });
  cases.forEach((item) => {
    const parent = cases.findIndex((x) => x.key === item.parent);
    if (cases[parent]) addNote(item, cases[parent], parent);
  });
  return cases;
}
export default function WorkspaceView({
  active,
  drafts,
  projects,
  updateProject,
  switchProject,
  brand,
  connection,
  initialChat,
  sendMessage,
  state,
  workspace,
  api,
  apply,
}: Props) {
  const { id: projectId } = active;
  const standalone = !workspace.access && projectId === "new";
  const {
    mode: currentMode,
    study,
    setStudy,
    menu,
    setMenu,
    editor,
    edit,
    chatId,
    setChat,
    captureNavigation,
    go,
  } = useNavigation(active, initialChat, !!workspace.access);
  const showingLab = currentMode === "lab";
  const drawer = useDrawer("Menu", menu, setMenu, !showingLab);
  const mode = showingLab ? "project" : currentMode;
  const [memoryId, focusMemory] = useState<string | null>(null);
  const [tab, goTab] = useState<LibraryProps["tab"]>("chats");
  const [selected, select] = useState(0);
  const [draft, update] = useState<Draft>({});
  const [modal, setModal] = useState<Modal | null>(null);
  const [generation, reset] = useState(0);
  const messageKey = draftKey(state.tenant, state.id, chatId);
  const openChat = (id: string | null = null) => {
    setChat(id);
    update({});
    reset((v) => v + 1);
    goTab("chats");
    go("project");
  };
  const openProject = () => openChat();
  const startNewChatHere = () => {
    drafts.edit(draftKey(state.tenant, state.id, null), "");
    openProject();
  };
  const newChat = () =>
    standalone || workspace.access ? startNewChatHere() : switchProject("new");
  const chat = state.chats.find((c) => c.id === chatId);
  const editable = canPrepare(
    workspace.access,
    workspace.options,
    chat?.plan?.inputs.method,
    draft.plan?.inputs.method,
  );
  const published = !workspace.access && projectId === "Commerce";
  const [exportError, setExportError] = useState("");
  const cases = projectCases(state, published, standalone, workspace);
  async function verifiedExport() {
    const result = await api("export", { revision: state.revision });
    if (
      result.state.tenant !== state.tenant ||
      result.state.id !== state.id ||
      result.state.revision !== state.revision
    )
      throw Error("Reload before exporting this project.");
    return result.state;
  }
  async function downloadFile(file: string) {
    const expected = state.files.find((item) => item.id === file);
    const original = await api("download", { file, revision: state.revision });
    if (
      !expected ||
      original.id !== file ||
      original.content.revision !== expected.content.revision ||
      original.name !== expected.name
    )
      throw Error("Reload before downloading this file.");
    save(original.name, "text/plain", original.text);
  }
  async function downloadBrief(item: Report) {
    setExportError("");
    try {
      const snapshot = await verifiedExport();
      const report = projectCases(
        snapshot,
        published,
        standalone,
        workspace,
      ).find((row) => row.key === item.key);
      if (!report) throw Error("Reload the investigation before exporting.");
      exportBrief(report);
    } catch (err) {
      setExportError(err instanceof Error ? err.message : "Export failed.");
    }
  }
  async function change<K extends Mutation>(
    action: K,
    fields: Record<string, unknown>,
    headers?: Record<string, string>,
  ) {
    const result = await api(
      action,
      { ...fields, revision: state.revision },
      headers,
    );
    apply(result.state);
    return result;
  }
  async function send(data: ChatRequest & { engine: ModelRoute }) {
    const stillHere = captureNavigation();
    const nextChat = await sendMessage(chatId, data);
    if (stillHere()) setChat(nextChat);
  }
  async function submitEditor(values: Record<string, FormDataEntryValue>) {
    if (editor === "New project") {
      const stillHere = captureNavigation();
      const item = await createProject({
        name: String(values.name ?? ""),
        instructions: String(values.instructions ?? ""),
      });
      if (!stillHere()) return;
      updateProject(item);
      switchProject(item.id);
    } else if (editor === "Rename chat") {
      await change("rename", { ...values, chat: chatId });
    } else await change("settings", values);
  }
  function openPlanner() {
    const plan = chat?.plan;
    if (plan) update({ fields: plan.inputs, plan });
    go("plan");
  }
  function openItem(item: Artefact) {
    setChat(item.chat);
    if (item.kind === "plan") {
      update({ fields: item.data.inputs, plan: item.data });
      go("plan");
    } else {
      update({});
      select(cases.findIndex((c) => c.key === item.id));
      go("case");
    }
  }
  const start = (kind = "manual", retest: Report | null = null) => {
    setModal({ kind, retest });
    setMenu(false);
  };
  const beginProbe =
    standalone || workspace.access
      ? null
      : (initial: ProbeInput) => {
          setMenu(false);
          setModal({ probe: initial });
        };
  const executeProbe = openProbe({
    change,
    published,
    close: () => setModal(null),
    select,
    setChat,
    go,
  });
  async function add(observation: Submission) {
    if (!modal || modal.probe) return;
    const saved = await change("observe", {
      chat: modal.event?.parent
        ? state.artefacts.find((a) => a.id === modal.event?.parent)?.chat ||
          null
        : chatId,
      parent: modal.event?.parent || modal.retest?.key || null,
      observation,
    });
    setModal(null);
    if (!saved.artefact) return go("sources");
    setChat(saved.chat ?? null);
    select(
      saved.duplicate
        ? cases.findIndex((c) => c.key === saved.artefact)
        : cases.length,
    );
    go("case");
  }
  async function savePlan() {
    const { plan, catalogue, variant } = draft;
    if (!plan || !editable) return;
    const result = await change("save-plan", {
      chat: chatId,
      inputs: plan.inputs,
      queries: plan.scenarios.map((q) => q.text),
      catalogue: catalogue || null,
      variant: variant || null,
    });
    openChat(result.chat);
  }
  const r = cases[selected],
    show = mode === "case" || mode === "retest";
  const EvaluationLab = bookmarkedLab ?? LazyLab;
  const lab = showingLab && (
    <LabBoundary exit={() => go("project")}>
      <EvaluationLab
        {...{
          api,
          state,
          standalone,
          projects,
          projectId,
          switchProject,
          change,
          openItem,
          save,

          go,
        }}
        knowledgeFiles={() => {
          openProject();
          goTab("files");
        }}
        page={study}
        show={setStudy}
        exit={() => go("project")}
        record={() => {
          go("sources");
          start();
        }}
      />
    </LabBoundary>
  );
  const names = {
    case: "Investigation",
    retest: "Retest",
    plan: "Plan investigation",
    sources: "Sources",
    learning: standalone ? "System map" : "Validation memory",
    project: chat ? "Chat" : standalone ? "New chat" : "Project",
  };
  return (
    <>
      <Activity mode={showingLab ? "hidden" : "visible"}>
        <div className="shell">
          {drawer.backdrop}
          <aside {...drawer.panel}>
            <div className="brand">
              <Tess /> Tess
              {drawer.close}
            </div>
            <button
              className="new"
              disabled={workspace.access?.prepare === false}
              onClick={newChat}
            >
              <Plus /> New chat
            </button>
            <nav>
              <button
                className={mode === "plan" ? "current" : ""}
                disabled={workspace.access?.prepare === false}
                onClick={openPlanner}
              >
                <FileText /> Plan investigation
              </button>
              <button
                disabled={workspace.access?.upload === false}
                onClick={() => start()}
              >
                <ShoppingBag /> Record observation
              </button>
              <button
                className={mode === "sources" ? "current" : ""}
                onClick={() => go("sources")}
              >
                <Database /> Sources
              </button>
            </nav>
            <div className="label">Projects</div>
            {!workspace.access && (
              <button
                onClick={() => {
                  edit("New project");
                  setMenu(false);
                }}
              >
                <FolderPlus /> New project
              </button>
            )}
            <div className="projectList">
              {projects.map((p) => (
                <button
                  key={p.id}
                  className={p.id === projectId ? "current" : ""}
                  disabled={p.unavailable}
                  title={p.name}
                  onClick={() =>
                    p.id === projectId ? openProject() : switchProject(p.id)
                  }
                >
                  <FolderOpen />
                  <span>{p.name}</span>
                </button>
              ))}
            </div>
            <div className="label">
              {standalone ? "Standalone chats" : "Project chats"}
            </div>
            {!standalone && (
              <button
                disabled={workspace.access?.prepare === false}
                onClick={startNewChatHere}
              >
                <Plus /> New chat in project
              </button>
            )}
            <div className="recent">
              {state.chats.map((c) => (
                <button
                  key={c.id}
                  className={chatId === c.id ? "current" : ""}
                  title={c.name}
                  onClick={() => openChat(c.id)}
                >
                  <MessageSquareText />
                  <span>{c.name}</span>
                </button>
              ))}
            </div>
            <div className="bottom">
              <button
                className={mode === "learning" ? "current" : ""}
                disabled={workspace.access?.validate === false}
                onClick={() => go("learning")}
              >
                <Workflow />
                {standalone ? "How Tess learns" : "Validation memory"}
              </button>
              <button onClick={() => go("lab")}>
                <FlaskConical /> Evaluation lab
              </button>
              <div className="local">
                <Monitor />{" "}
                {workspace.access
                  ? workspace.tenant
                  : workspace.connection.demo
                    ? "Demo · Your own key"
                    : "Personal workspace"}
              </div>
            </div>
          </aside>
          <main inert={menu} key={mode + generation}>
            <header className="top">
              {drawer.trigger}
              <button className="breadcrumb" onClick={openProject}>
                {state.name}
              </button>
              <span className="slash">/</span>
              {names[mode]}
              {mode === "project" && !workspace.connection.demo && (
                <button
                  className="identityButton"
                  aria-label="Tess in motion"
                  onClick={() => brand.open(true)}
                >
                  <Shapes />
                  <span>Tess in motion</span>
                </button>
              )}
              {mode !== "project" && chat && (
                <button className="backChat" onClick={() => openChat(chatId)}>
                  View chat
                </button>
              )}
              {show && (
                <button
                  className="jump"
                  onClick={() =>
                    document.getElementById("brief")?.scrollIntoView()
                  }
                >
                  Brief <ArrowDown />
                </button>
              )}
            </header>
            {state.legacy_baseline && (
              <p role="note">
                Content checks began at revision {state.legacy_baseline}.
                Earlier settings and contents are unverified.
              </p>
            )}
            {mode === "project" && (
              <ProjectView
                {...{
                  drafts,
                  messageKey,
                  state,
                  chat,
                  workspace,
                  edit,
                  send,
                  tab,
                  goTab,
                  openChat,
                  openItem,
                  downloadFile,
                  openPlanner,
                }}
                remember={async (fields) => {
                  const result = await change("remember-check", fields);
                  focusMemory(result.case);
                  go("learning");
                }}
                validate={(claim) =>
                  api("validate", { claim, revision: state.revision })
                }
                reviewMatch={(fields) => change("review-match", fields)}
                suggest={(fields) =>
                  api("suggest", { ...fields, revision: state.revision })
                }
                newChat={newChat}
                connection={connection}
                standalone={standalone}
                startNewChatHere={startNewChatHere}
                upload={(data) => change("upload", data)}
                example={
                  published
                    ? () => {
                        select(0);
                        setChat(null);
                        go("case");
                      }
                    : null
                }
              />
            )}
            {r && show && (
              <div className="columns">
                <div className="story" key={mode}>
                  {mode === "case" ? (
                    <Evidence
                      r={r}
                      files={state.files}
                      change={change}
                      api={api}
                      revision={state.revision}
                    >
                      {!standalone &&
                        r.key !== "published" &&
                        ((!workspace.access && !r.corrected) ||
                          r.receipts.length > 0) && (
                          <NextObservation
                            key={r.key + state.revision}
                            report={r}
                            revision={state.revision}
                            rows={r.receipts}
                            {...{ api, change }}
                          />
                        )}
                      {beginProbe && r.key !== "published" && !r.corrected && (
                        <button
                          className="primary"
                          onClick={() =>
                            beginProbe({
                              question: r.capture.question,
                              market: r.capture.market,
                              target: r.comparison.target,
                            })
                          }
                        >
                          Probe this question <ArrowRight />
                        </button>
                      )}
                    </Evidence>
                  ) : (
                    <Retest
                      r={r}
                      back={() => go("case")}
                      start={() =>
                        start(
                          {
                            "Model API export": "responses",
                            "SerpApi export": "serpapi",
                            "Profound export": "profound",
                          }[r.capture.source] || "manual",
                          r,
                        )
                      }
                    />
                  )}
                </div>
                <div className="inspector" id="brief">
                  <header>
                    <FileText />
                    Investigation brief
                    <button
                      disabled={workspace.access?.export === false}
                      onClick={() => downloadBrief(r)}
                    >
                      <Download /> Export
                    </button>
                  </header>
                  {exportError && <p role="alert">{exportError}</p>}
                  <Brief
                    r={r}
                    planning={mode === "retest"}
                    retest={
                      workspace.access?.upload === false
                        ? undefined
                        : () => go(mode === "case" ? "retest" : "case")
                    }
                  />
                </div>
              </div>
            )}
            {mode === "plan" && (
              <Planner
                {...{
                  editable,
                  draft,
                  update,
                  workspace,
                  api,
                  fileData,
                  save,
                  savePlan,
                  verifiedExport,
                }}
                probe={beginProbe}
                capture={(plan, q) =>
                  setModal({
                    kind: "manual",
                    proposed: {
                      method: plan.method,
                      capture: { question: q.text, market: plan.inputs.market },
                      comparison: {
                        target: plan.inputs.product,
                        expected_sku: plan.inputs.sku,
                      },
                    },
                  })
                }
              />
            )}
            {mode === "learning" && workspace.access?.validate === false && (
              <p role="alert">Validation memory unavailable.</p>
            )}
            {mode === "learning" && workspace.access?.validate !== false && (
              <Learning
                {...{ standalone, state, api, openItem, openProject }}
                focus={memoryId}
                feedback={(fields) => change("validation-feedback", fields)}
              />
            )}
            {mode === "sources" && (
              <Sources
                {...{ start, api, state, openItem, change }}
                probe={beginProbe}
                link={(event, retry) =>
                  setModal({ kind: event.kind, event, retry })
                }
              />
            )}
          </main>
          {modal?.probe && (
            <ProbeDialog
              initial={modal.probe}
              close={() => setModal(null)}
              api={api}
              revision={state.revision}
              chat={chatId}
              execute={executeProbe}
            />
          )}
          {modal && !modal.probe && (
            <Import
              close={() => setModal(null)}
              add={add}
              initial={modal.kind}
              retest={modal.retest}
              event={modal.event}
              retry={modal.retry}
              proposed={modal.proposed}
            />
          )}
          {editor && (
            <EditDialog
              type={editor}
              initial={
                editor === "Rename chat"
                  ? chat
                  : editor === "Project settings"
                    ? state
                    : null
              }
              close={() => edit("")}
              loadHistory={async () => {
                const result = await api("settings-history", {
                  revision: state.revision,
                });
                if (result.revision !== state.revision)
                  throw Error("Reload to view settings history.");
                return result;
              }}
              submit={submitEditor}
            />
          )}
        </div>
      </Activity>
      {lab}
    </>
  );
}
