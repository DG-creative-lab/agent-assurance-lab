import { release, type ReleaseInfo, type LabApi } from "./features/lab/viewer";
import { catalogueSchema, type Catalogue, type Project } from "./app/contracts";
import type { History, ReviewProps } from "./features/knowledge/contracts";
type Visit = (id: string) => void;
type Props = Omit<ReviewProps, "page" | "log" | "actions" | "visit"> & {
  state: { name: string; legacy_baseline?: number };
} & Omit<React.ComponentProps<typeof Study>, "item" | "setStudy"> & {
    projects: Project[];
    projectId: string;
    standalone: boolean;
    switchProject: (id: string, page: string) => void;
    initial: string;
    exit: () => void;
  };
import { historySchema } from "./features/knowledge/contracts";
import { validate } from "./shared/api";
import { PatternReview } from "./AuthorityLab";
import React, { useEffect, useState } from "react";
import {
  Activity,
  BookOpen,
  ChevronLeft,
  FlaskConical,
  Folder,
  Inbox,
  Menu,
  Network,
  Tag,
} from "lucide-react";
import { Tess } from "./Identity";
import Study from "./Study";
import ProjectReview from "./ProjectReview";
import "./evaluation.css";

const icons: Record<string, typeof Inbox> = {
  inbox: Inbox,
  cases: Folder,
  knowledge: BookOpen,
  activity: Activity,
  patterns: Network,
  evaluations: FlaskConical,
  releases: Tag,
};
const descriptions: Record<string, string> = {
  inbox: "Review new evidence before changing a decision.",
  cases: "Trace a shopper question back to the answer, sources and checks.",
  knowledge:
    "Connect shopper needs to offers, trace decisions and review changes in the evidence.",
  activity: "See what triggered each check and what happened next.",
  patterns: "Decide which lessons have enough evidence for wider use.",
  evaluations: "Choose a question to inspect its evidence and test procedure.",
  releases: "Check the active reader and the evidence for changing it.",
};

function Release({ api, visit }: { api: LabApi; visit: Visit }) {
  const [active, set] = useState<ReleaseInfo | null>(null),
    [error, fail] = useState("");
  useEffect(() => {
    let mounted = true;
    api("lab-release")
      .then((result) => {
        if (mounted) set(validate(release, result));
      })
      .catch((e) => {
        if (mounted) fail(e.message);
      });
    return () => {
      mounted = false;
    };
  }, [api]);
  if (!active)
    return <p role="status">{error || "Checking active version…"}</p>;
  return (
    <div className="evNotice">
      <div className="evMeta">
        Active · {active.packaged ? "Packaged" : "Local promotion"}
      </div>
      <h2>
        {active.name} {active.version}
      </h2>
      <p>Instruction fingerprint · {active.digest.slice(0, 16)}</p>
      <p>
        The recorded study is historical. Approval and rollback require a
        separate operator command.
      </p>
      <button className="evPrimary" onClick={() => visit("skills")}>
        Compare versions
      </button>
      <button className="evPrimary" onClick={() => visit("substitutions")}>
        Review models, skills and rules
      </button>
    </div>
  );
}

function Evaluations({
  studies,
  visit,
}: {
  studies: Catalogue["studies"];
  visit: Visit;
}) {
  const [id, select] = useState(studies[0]?.id);
  const selected = studies.find((s) => s.id === id);
  if (!selected) return <p>No studies available.</p>;
  return (
    <div className="evGrid">
      <div className="evChoices">
        {studies.map((s, i) => (
          <React.Fragment key={s.id}>
            {s.subject !== studies[i - 1]?.subject && (
              <div className="evMeta">{s.subject}</div>
            )}
            <button aria-pressed={id === s.id} onClick={() => select(s.id)}>
              <strong>{s.question}</strong>
              <small>{s.origin}</small>
            </button>
          </React.Fragment>
        ))}
      </div>
      <div className="evDetail">
        <div className="evMeta">{selected.subject}</div>
        <h2>{selected.question}</h2>
        <div className="evSteps">
          <div>
            <b>Evidence</b>
            <p>{selected.origin} · Platform study</p>
          </div>
          <div>
            <b>How it runs</b>
            <p>
              {selected.mode}.{" "}
              {selected.mode === "Local simulation"
                ? "Choose when to run it after opening."
                : "Opening this view makes no model calls."}
            </p>
          </div>
        </div>
        <button className="evPrimary" onClick={() => visit(selected.id)}>
          {id === "cycle"
            ? "Open guide"
            : selected.mode === "Local simulation"
              ? "Open simulation"
              : "Inspect recording"}
        </button>
      </div>
    </div>
  );
}

export default function EvaluationLab(props: Props) {
  const {
    api,
    state,
    projectId,
    standalone,
    projects,
    switchProject,
    initial,
    exit,
    save,
  } = props;
  const [catalogue, set] = useState<Catalogue | null>(null),
    [error, fail] = useState(""),
    [page, show] = useState(initial),
    [menu, toggle] = useState(false),
    [log, update] = useState<History | null>(null);
  useEffect(() => {
    let active = true;
    set(null);
    update(null);
    fail("");
    api("catalogue")
      .then(async (raw) => {
        const cat = validate(catalogueSchema, raw);
        if (!active) return;
        set(cat);
        if (!standalone && cat.project.activity) {
          const value = await api("lab-history", { revision: state.revision });
          if (active) {
            const history = validate(historySchema, value);
            if (history.revision !== state.revision)
              throw Error("Project changed. Reload before continuing.");
            update(history);
          }
        }
      })
      .catch((e) => {
        if (active) fail(e.message);
      });
    return () => {
      active = false;
    };
  }, [api, standalone, state.revision]);
  useEffect(() => {
    history.replaceState(
      null,
      "",
      "#lab/" + encodeURIComponent(page) + (standalone ? "" : "/" + projectId),
    );
    window.scrollTo(0, 0);
  }, [page, projectId, standalone]);
  const visit = (id: string) => {
    show(id);
    toggle(false);
  };
  const study = catalogue?.studies.find((item) => item.id === page);
  const selected = study ? "evaluations" : page;
  const project = Object.hasOwn(catalogue?.project || {}, page);
  const platform = Object.hasOwn(catalogue?.platform || {}, selected);
  function links(items: Record<string, string>) {
    return Object.entries(items).map(([id, name]) => {
      const Icon = icons[id] ?? BookOpen;
      return (
        <button
          key={id}
          className={selected === id ? "current" : ""}
          aria-current={selected === id ? "page" : undefined}
          onClick={() => visit(id)}
        >
          <Icon />
          {name}
          {id === "inbox" && !!log?.pending.length && (
            <span>{log.pending.length}</span>
          )}
        </button>
      );
    });
  }
  const choose = (
    <select
      aria-label="Client project"
      value={projectId}
      onChange={(e) => switchProject(e.target.value, "inbox")}
    >
      <option value="new" disabled>
        Select project
      </option>
      {projects.map((p) => (
        <option key={p.id} value={p.id} disabled={p.unavailable}>
          {p.name}
        </option>
      ))}
    </select>
  );
  return (
    <div className="shell evShell">
      {menu && (
        <button
          className="veil"
          aria-label="Close navigation"
          onClick={() => toggle(false)}
        />
      )}
      <aside className={menu ? "shown" : ""}>
        <div className="brand">
          <Tess />
          Tess <span>/ Lab</span>
        </div>
        <nav aria-label="Evaluation Lab">
          <div className="label">Client project</div>
          {choose}
          {catalogue && links(catalogue.project)}
          {!!catalogue?.platform.evaluations && (
            <>
              <div className="label">Platform</div>
              {links(catalogue.platform)}
            </>
          )}
        </nav>
        <button className="evExit" onClick={exit}>
          <ChevronLeft />
          Back to workspace
        </button>
      </aside>
      <main>
        <header className="top">
          <button
            className="hamburger"
            aria-label="Lab menu"
            onClick={() => toggle(true)}
          >
            <Menu />
          </button>
          <button onClick={exit}>Tess</button>
          <span>/</span> Evaluation Lab
          {catalogue && (
            <span className="evRole">
              {catalogue.platform.evaluations
                ? "Local operator"
                : "Project access"}
            </span>
          )}
        </header>
        <div className="evBody">
          {project && state.legacy_baseline && (
            <p role="note">
              Content checks began at revision {state.legacy_baseline}. Earlier
              settings and contents are unverified.
            </p>
          )}
          {error && <p role="alert">{error}</p>}
          {!catalogue ? (
            !error && <p role="status">Opening Lab…</p>
          ) : study ? (
            <Study
              key={study.id}
              item={study}
              setStudy={visit}
              {...{ api, save }}
            />
          ) : project || platform ? (
            <>
              <div className="evMeta">
                {project
                  ? "Client project · " + state.name
                  : "Platform · Operator"}
              </div>
              <h1>
                {project ? catalogue.project[page] : catalogue.platform[page]}
              </h1>
              <p>{descriptions[page]}</p>
              {project ? (
                log && (
                  <ProjectReview
                    key={page}
                    {...props}
                    {...{ log, page, visit }}
                    actions={catalogue.actions}
                  />
                )
              ) : page === "evaluations" ? (
                <Evaluations studies={catalogue.studies} visit={visit} />
              ) : page === "patterns" ? (
                <PatternReview api={api} visit={visit} />
              ) : (
                <Release api={api} visit={visit} />
              )}
            </>
          ) : (
            <div className="evNotice">
              <div className="evMeta">Evaluation Lab</div>
              <h1>
                {standalone && page === "inbox"
                  ? "Choose a project"
                  : "View unavailable"}
              </h1>
              <p>
                {standalone
                  ? "Select a project to review its cases, knowledge and activity."
                  : "This view is unavailable in your current scope."}
              </p>
              {standalone ? (
                choose
              ) : (
                <button onClick={() => visit("inbox")}>
                  Open review inbox
                </button>
              )}
              {catalogue.platform.evaluations && (
                <button
                  className="evPrimary"
                  onClick={() => visit("evaluations")}
                >
                  Browse evaluations
                </button>
              )}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
