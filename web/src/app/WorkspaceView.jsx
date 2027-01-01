import {Brief,Evidence,Retest,exportBrief,addNote} from "../features/evidence/Brief";
import {openProbe} from "../features/sources/openProbe";
import {Import,Sources} from "../features/sources/Sources";
import LabBoundary from "./LabBoundary";
import { lazy, Activity } from "react";
// Fetch only the view code alongside project discovery for a direct bookmark.
// Authorised catalogue and recording reads still wait for the scoped workspace.
const loadLab = () => import("../EvaluationLab");
const LazyLab = lazy(loadLab);
let bookmarkedLab;
if (location.hash.startsWith("#lab/")) {
  loadLab()
    .then((module) => {
      bookmarkedLab = module.default;
    })
    .catch(() => {
      // Let the route boundary present the failed import once the workspace opens.
    });
}
import { ReviewClaim } from "../Quality";
import { ProbeDialog, ProbeHistory, Answer } from "../Probes";
import {
  NextObservation,
  CollectionReceipts,
  exportChecks,
} from "../Acquisition";
import {
  Acquisition,
  ObservationHistory,
  Permission,
} from "../Observations";
import { coverage, provenance } from "../observationHistory";
import Learning from "../Learning";
import React, { useState, useEffect, useRef } from "react";

import {
  ArrowDown,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  ChevronLeft,
  CircleAlert,
  CircleCheck,
  CircleDashed,
  FolderOpen,
  FolderPlus,
  Database,
  Download,
  FileText,
  FlaskConical,
  Globe2,
  Shapes,
  Link2,
  Menu,
  MessageSquareText,
  Monitor,
  Plus,
  Search,
  ShoppingBag,
  Upload,
  Workflow,
  X,
} from "lucide-react";
import "../style.css";
import { ProjectView, EditDialog } from "../Project";
import Routing from "../Routing";
import Planner from "../Planner";
import Consideration from "../Consideration";
import { Tess } from "../Identity";

import "../identity.css";

import { newProject as createProject } from "./contracts";
import { useNavigation } from "./navigation";
import {
  money,
  date,
  siteLabel,
  state,
  id,
  save,
  fileData,
} from "../shared/format";
function SingleCases({ api }) {
  const [rows, setRows] = useState([]),
    [error, setError] = useState("");
  useEffect(() => {
    api("lab")
      .then(setRows)
      .catch((e) => setError(e.message));
  }, []);
  return (
    <>
      {error && <div role="alert">{error}</div>}
      <Routing api={api} />
      <div className="kicker">02　Recommendation and handoff</div>
      {[...new Set(rows.map((r) => r.category))].map((name) => (
        <section key={name}>
          <h3>{name}</h3>
          <p>{rows.find((r) => r.category === name).mission} · Target A</p>
          {rows
            .filter((r) => r.category === name)
            .map((r) => (
              <details key={r.condition}>
                <summary>
                  {r.condition}
                  <span>{r.title}</span>
                </summary>
                <p>
                  Delivered {r.delivered.join(", ")} · Chose {r.chosen} · Opened{" "}
                  {r.opened}
                </p>
                <p>
                  Target included · {state(r.included, "Yes", "No")}　 Fit ·{" "}
                  {state(r.fit, "Yes", "No")}　 Variant ·{" "}
                  {state(r.handoff, "Matches", "Differs")}
                </p>
                <p>
                  Conditional recommendation ·{" "}
                  {r.eligible
                    ? r.matches + "/" + r.eligible
                    : "Unavailable (0 eligible)"}
                </p>
                {Object.entries(r.offers).map(([k, v]) => (
                  <div key={k}>
                    {k}　{Object.values(v).join(" / ")}
                  </div>
                ))}
                <p>
                  {r.owner} · {r.retest}
                </p>
                <p>{r.recheck}</p>
              </details>
            ))}
        </section>
      ))}
    </>
  );
}

function Simulation({ api, study }) {
  return study === "single" ? (
    <SingleCases api={api} />
  ) : (
    <Consideration api={api} save={save} fileData={fileData} />
  );
}

export default function WorkspaceView({
  active,
  projects,
  updateProject,
  switchProject,
  brand,
  connection,
  initialChat,
  state,
  workspace,
  api,
  apply,
}) {
  const { id: projectId } = active;
  const standalone = projectId === "new";
  const {
    mode: currentMode,
    menu,
    setMenu,
    editor,
    edit,
    chatId,
    setChat,
    navigation,
    go,
  } = useNavigation(active, initialChat);
  const showingLab = currentMode === "lab";
  const mode = showingLab ? "project" : currentMode;
  const [memoryId, focusMemory] = useState(null);
  const [tab, goTab] = useState("chats");
  const [selected, select] = useState(0);
  const [draft, update] = useState({});
  const [modal, setModal] = useState(null);
  const [generation, reset] = useState(0);
  const openChat = (id = null) => {
    setChat(id);
    update({});
    reset((v) => v + 1);
    goTab("chats");
    go("project");
  };
  const fresh = () => openChat(null);
  const newChat = () => (standalone ? fresh() : switchProject("new"));
  const chat = state.chats.find((c) => c.id === chatId);
  const published = projectId === "Commerce";
  const { corrected } = coverage(state.observations);
  const cases = state.artefacts
    .filter((x) => x.kind === "investigation")
    .map((a) => ({
      ...a.data,
      key: a.id,
      parent: a.parent,
      chat: a.chat,
      corrected: corrected.has(a.data.acquisition?.id),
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
  if (published)
    cases.unshift({ ...workspace.case, key: "published", receipts: [],runs:[],readings:[],reviews:[] });
  cases.forEach((item) => {
    const parent = cases.findIndex((x) => x.key === item.parent);
    if (parent >= 0) addNote(item, cases[parent], parent);
  });
  async function change(action, fields, headers) {
    const result = await api(
      action,
      { ...fields, revision: state.revision },
      headers,
    );
    apply(result.state);
    return result;
  }
  async function send({ engine, ...fields }) {
    const current = navigation.current;
    const result = await change(
      engine === "rules" ? "message" : "live",
      { ...fields, chat: chatId },
      engine === "rules" ? undefined : connection.headers(engine),
    );
    if (current === navigation.current) setChat(result.chat);
  }
  async function submitEditor(values) {
    if (editor === "New project") {
      const item = await createProject(values);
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
  function openItem(item) {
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
  const start = (kind = "manual", retest = null) => {
    setModal({ kind, retest });
    setMenu(false);
  };
  const beginProbe = standalone
    ? null
    : (initial) => {
        setMenu(false);
        setModal({ probe: initial });
      };
  const executeProbe=openProbe({change,published,close:()=>setModal(null),select,setChat,go});
  async function add(observation) {
    const saved = await change("observe", {
      chat: modal.event?.parent
        ? state.artefacts.find((a) => a.id === modal.event.parent)?.chat || null
        : chatId,
      parent: modal.event?.parent || modal.retest?.key || null,
      observation,
    });
    setModal(null);
    if (!saved.artefact) return go("sources");
    setChat(saved.chat);
    select(
      saved.duplicate
        ? cases.findIndex((c) => c.key === saved.artefact)
        : cases.length,
    );
    go("case");
  }
  async function savePlan() {
    const { plan, catalogue, variant } = draft;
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
          Simulation,
          go,
        }}
        knowledgeFiles={() => {
          fresh();
          goTab("files");
        }}
        initial={active.study || "inbox"}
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
          {menu && (
            <button
              className="veil"
              aria-label="Close navigation"
              onClick={() => setMenu(false)}
            />
          )}
          <aside className={menu ? "shown" : ""}>
            <div className="brand">
              <Tess /> Tess
            </div>
            <button className="new" onClick={newChat}>
              <Plus /> New chat
            </button>
            <nav>
              <button
                className={mode === "plan" ? "current" : ""}
                onClick={openPlanner}
              >
                <FileText /> Plan investigation
              </button>
              <button onClick={() => start()}>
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
            <button
              onClick={() => {
                edit("New project");
                setMenu(false);
              }}
            >
              <FolderPlus /> New project
            </button>
            <div className="projectList">
              {projects.map((p) => (
                <button
                  key={p.id}
                  className={p.id === projectId ? "current" : ""}
                  title={p.name}
                  onClick={() =>
                    p.id === projectId ? fresh() : switchProject(p.id)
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
              <button onClick={fresh}>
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
                {workspace.connection.demo
                  ? "Demo · Your own key"
                  : "Personal workspace"}
              </div>
            </div>
          </aside>
          <main key={mode + generation}>
            <header className="top">
              <button
                aria-label="Menu"
                className="hamburger"
                onClick={() => setMenu(true)}
              >
                <Menu />
              </button>
              <button className="breadcrumb" onClick={fresh}>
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
            {mode === "project" && (
              <ProjectView
                {...{
                  state,
                  chat,
                  workspace,
                  edit,
                  send,
                  tab,
                  goTab,
                  openChat,
                  openItem,
                  save,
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
                fresh={fresh}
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
                        (!r.corrected || r.receipts.length > 0) && (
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
                    <button onClick={() => exportBrief(r)}>
                      <Download /> Export
                    </button>
                  </header>
                  <Brief
                    r={r}
                    planning={mode === "retest"}
                    retest={() => go(mode === "case" ? "retest" : "case")}
                  />
                </div>
              </div>
            )}
            {mode === "plan" && (
              <Planner
                {...{ draft, update, workspace, api, fileData, save, savePlan }}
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
            {mode === "learning" && (
              <Learning
                {...{ standalone, state, api, openItem, fresh }}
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
              submit={submitEditor}
            />
          )}
        </div>
      </Activity>
      {lab}
    </>
  );
}
