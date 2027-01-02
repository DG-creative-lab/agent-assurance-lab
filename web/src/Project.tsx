import { canPrepare } from "./shared/access";
import type { Claim, Validation } from "./features/evidence/contracts";
import ClaimCheck from "./ClaimCheck";
import type { MessageDrafts } from "./features/chat/MessageDrafts";
import React, {
  useState,
  useLayoutEffect,
  useRef,
  useSyncExternalStore,
} from "react";
import {
  ArrowUp,
  ArrowUpRight,
  ChevronRight,
  FileText,
  FolderOpen,
  Paperclip,
  Pencil,
  Plus,
  Settings2,
  X,
} from "lucide-react";
import "./project.css";
import { Tess } from "./Identity";
import { ModelPicker } from "./Connection";

import type {
  Chat,
  ChatRequest,
  Search,
  Review,
  PlanItem,
  SuggestionsData,
  LibraryState,
} from "./features/chat/contracts";
import type { ModelRoute, ConnectionConfig, useConnection } from "./Connection";
import {
  type LibraryProps,
  Library,
  kind,
  stamp,
} from "./features/chat/Library";
import { Suggestions, WorkingContext } from "./features/chat/Suggestions";
export { EditDialog } from "./features/chat/EditDialog";
type ProjectProps = LibraryProps & {
  chat?: Chat;
  drafts: MessageDrafts;
  messageKey: string;
  workspace: {
    options: Record<string, string>;
    connection: ConnectionConfig;
    access?: {
      settings: boolean;
      prepare: boolean;
      validate: boolean;
      upload: boolean;
      download: boolean;
    };
  };
  edit: (type: "Project settings" | "Rename chat") => void;
  send: (data: ChatRequest & { engine: ModelRoute }) => Promise<void>;
  newChat: () => void;
  connection: ReturnType<typeof useConnection>;
  standalone: boolean;
  startNewChatHere: () => void;
  suggest: (data: Search) => Promise<SuggestionsData>;
  reviewMatch: (
    data: Review,
  ) => Promise<{ preview: SuggestionsData; state: LibraryState }>;
  validate: (claim: Claim) => Promise<Validation>;
  remember: (data: Record<string, unknown>) => Promise<void>;
  openPlanner: () => void;
};
type Activity = "idle" | "thinking" | "searching" | "reviewing";
type Preview = { message: string; method: string } & {
  result: SuggestionsData;
  revision: number;
};
export function ProjectView({
  drafts,
  messageKey,
  state,
  chat,
  workspace,
  edit,
  send,
  newChat,
  connection,
  standalone,
  startNewChatHere,
  suggest,
  reviewMatch,
  validate,
  remember,
  tab,
  goTab,
  openChat,
  openItem,
  upload,
  downloadFile,
  example,
  openPlanner,
}: ProjectProps) {
  // Keep apparent credentials local to this composer, never in the draft store.
  const [privateInput, setPrivateInput] = useState("");
  const draft = useSyncExternalStore(drafts.subscribe, () =>
    drafts.read(messageKey),
  );
  const message = privateInput || draft;
  const [entry, setEntry] = useState("question"),
    [basis, setBasis] = useState<PlanItem | null>(null),
    [file, pin] = useState("");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [searchId, startSearch] = useState(0);
  const [newReply, markReply] = useState(false);
  const config = workspace.connection;
  const engine = connection.route || (config.personal ? "personal" : "rules");
  const [method, choose] = useState("auto"),
    [activity, setActivity] = useState<Activity>("idle"),
    [error, setError] = useState("");
  const box = useRef<HTMLTextAreaElement>(null),
    end = useRef<HTMLDivElement>(null);
  const busy = activity !== "idle";
  const canSend = canPrepare(
    workspace.access,
    workspace.options,
    chat?.plan?.inputs.method ?? basis?.data.inputs.method,
  );
  const phase =
    activity === "thinking" || activity === "searching" ? activity : "ready";
  const origin = chat
    ? state.artefacts.find((a) => a.id === chat.basis)
    : basis;
  const doc = state.files.find((d) => d.id === (chat ? chat.file : file));
  // Finish conversation scrolling before the parent drawer restores focus.
  // A passive effect would scroll the focused Menu out of view on Lab return.
  useLayoutEffect(() => {
    if (chat) end.current?.scrollIntoView({ block: "end" });
  }, [chat]);
  const keyPattern = /\bsk-[a-zA-Z0-9_-]{30,512}\b/;
  function containsKey() {
    if (!keyPattern.test(message)) return false;
    setError(
      config.demo
        ? "Keep API keys out of chat. Use Choose model to connect."
        : "Remove the API key before sending. Configure credentials in the private environment file.",
    );
    return true;
  }
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!canSend || !message.trim() || busy || containsKey()) return;
    setActivity("thinking");
    setError("");
    try {
      await send({
        text: message.trim(),
        engine,
        entry,
        method,
        file: chat ? chat.file : file || null,
        basis: origin?.id || null,
      });
      markReply(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setActivity("idle");
    }
  }
  async function checkContext() {
    if (containsKey()) return;
    setError("");
    startSearch((id) => id + 1);
    setActivity("searching");
    try {
      const result = await suggest({ text: message, method });
      setPreview({ result, message, method, revision: state.revision });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setActivity("idle");
    }
  }
  async function rateSource(review_key: string, value: string | null) {
    if (busy || !current) return;
    setActivity("reviewing");
    setError("");
    try {
      const result = await reviewMatch({
        text: message,
        method,
        review_key,
        value,
      });
      setPreview({
        result: result.preview,
        message,
        method,
        revision: result.state.revision,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed.");
    } finally {
      setActivity("idle");
    }
  }
  const current =
    preview &&
    preview.message === message &&
    preview.method === method &&
    preview.revision === state.revision;
  const composer = (
    <form className="composer" onSubmit={submit}>
      {!chat && basis && (
        <div className="planSource">
          <span>
            Assumptions from {basis.name} · {stamp(basis.created)}
          </span>
          <button
            type="button"
            aria-label="Remove plan"
            onClick={() => setBasis(null)}
          >
            <X />
          </button>
        </div>
      )}
      <textarea
        ref={box}
        disabled={busy}
        autoFocus={!chat}
        rows={chat ? 2 : 3}
        maxLength={4000}
        aria-label="Message"
        placeholder={
          chat
            ? "Reply to the planner…"
            : entry === "brief"
              ? "Describe the campaign, audience and outcome you want to test…"
              : standalone
                ? "Ask Tess about a brand, product or shopper’s decision…"
                : "What would you like to investigate?"
        }
        value={message}
        onChange={(e) => {
          const value = e.target.value;
          const sensitive = keyPattern.test(value);
          setPrivateInput(sensitive ? value : "");
          drafts.edit(messageKey, sensitive ? "" : value);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            e.currentTarget.form?.requestSubmit();
          }
        }}
      />
      <div className="tools">
        {workspace.access ? (
          <span>Rules</span>
        ) : (
          <ModelPicker
            connection={connection}
            config={config}
            source={engine}
            disabled={busy}
          />
        )}
        {!chat ? (
          <>
            <select
              value={entry}
              aria-label="Start with"
              onChange={(e) => setEntry(e.target.value)}
            >
              <option value="question">Question</option>
              <option value="brief">Campaign brief</option>
            </select>
            <select
              aria-label="Method"
              value={method}
              onChange={(e) => choose(e.target.value)}
            >
              <option value="auto">Auto method</option>
              {Object.entries(workspace.options).map(([id, title]) => (
                <option key={id} value={id}>
                  {title}
                </option>
              ))}
            </select>
            {standalone ? null : state.files.length > 0 ? (
              <label className="pin">
                <Paperclip />
                <select
                  value={file}
                  onChange={(e) => pin(e.target.value)}
                  aria-label="Knowledge file"
                >
                  <option value="">Attach file</option>
                  {state.files.map((x) => (
                    <option key={x.id} value={x.id}>
                      {x.name}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <button type="button" onClick={() => goTab("files")}>
                <Paperclip /> Add file
              </button>
            )}
          </>
        ) : (
          <small>Enter to send</small>
        )}
        {!chat && !standalone && !workspace.access && (
          <button
            type="button"
            className="checkContext"
            disabled={busy || !message.trim()}
            onClick={checkContext}
            aria-busy={activity === "searching"}
          >
            <Tess
              phase={activity === "searching" ? "searching" : "ready"}
              searchId={searchId}
            />
            <span aria-live="polite">
              {activity === "searching" ? "Searching…" : "Find context"}
            </span>
          </button>
        )}
        <button
          className="send"
          disabled={busy || !message.trim()}
          aria-label="Send message"
        >
          <ArrowUp />
        </button>
      </div>
      {activity === "thinking" && (
        <small className="progress" role="status">
          <Tess phase={phase} />
          Thinking…
        </small>
      )}
    </form>
  );
  return (
    <div className={"projectPage" + (chat ? " conversation" : "")}>
      {!chat ? (
        <>
          {standalone ? (
            <div className="standaloneTitle">
              <Tess phase={phase} size="large" />
              <h1>What should we investigate?</h1>
              <p>Explore how AI agents find, compare and recommend products.</p>
            </div>
          ) : (
            <div className="projectName">
              <FolderOpen />
              <h1>{state.name}</h1>
              <button
                onClick={() => edit("Project settings")}
                disabled={workspace.access?.settings === false}
                aria-label="Project settings"
              >
                <Settings2 />
              </button>
            </div>
          )}
          {state.instructions && (
            <button
              className="contextSummary"
              disabled={workspace.access?.settings === false}
              onClick={() => edit("Project settings")}
            >
              {state.instructions.split("\n").join(" · ")}
            </button>
          )}
          {canSend && composer}
          {current && (
            <Suggestions
              preview={preview.result}
              review={rateSource}
              busy={busy}
              file={file}
              basis={basis}
              attach={(item, selected) => {
                if (item.kind === "plan")
                  setBasis(
                    selected
                      ? null
                      : (state.artefacts.find(
                          (x): x is PlanItem =>
                            x.id === item.id && x.kind === "plan",
                        ) ?? null),
                  );
                else pin(selected ? "" : item.id);
                box.current?.focus({ preventScroll: true });
              }}
            />
          )}
          <p className="quiet hint">
            {engine === "rules"
              ? workspace.access
                ? "Rules · Saved in this project"
                : "Offline · Saved on this computer"
              : engine === "personal"
                ? "Personal OpenAI credits · Your request and planning fields go to OpenAI"
                : "Billed to your " +
                  (engine === "openai" ? "OpenAI" : "OpenRouter") +
                  " account"}{" "}
            · Public or sanitised data only
          </p>
          {error && <p role="alert">{error}</p>}
          {!standalone && workspace.access?.validate !== false && (
            <ClaimCheck
              key={state.revision}
              validate={validate}
              state={state}
              remember={remember}
            />
          )}
          {!standalone && (
            <Library
              access={workspace.access}
              {...{
                state,
                tab,
                goTab,
                openChat,
                openItem,
                upload,
                downloadFile,
                example,
              }}
              canReuse={(item) =>
                canPrepare(
                  workspace.access,
                  workspace.options,
                  item.data.inputs.method,
                )
              }
              reuse={(item) => {
                setBasis(item);
                pin("");
                choose(item.data.inputs.method);
                goTab("chats");
                box.current?.focus();
                window.scrollTo(0, 0);
              }}
              pin={(id) => {
                pin(id);
                box.current?.focus();
                window.scrollTo(0, 0);
              }}
            />
          )}
        </>
      ) : (
        <>
          <div className="chatTitle">
            <h2>{chat.name}</h2>
            <button
              onClick={() => edit("Rename chat")}
              disabled={workspace.access?.prepare === false}
              aria-label="Rename chat"
            >
              <Pencil />
            </button>
          </div>
          <small>
            {chat.plan?.method || "Investigation"} ·{" "}
            {engine === "rules"
              ? "Offline"
              : config.label +
                " · " +
                (config.demo ? "Your credits" : "Personal credits")}
            {doc ? " · " + doc.name : ""}
          </small>
          {origin && (
            <button className="useFile" onClick={() => openItem(origin)}>
              Assumptions from {origin.name} · {stamp(origin.created)}{" "}
              <ArrowUpRight />
            </button>
          )}
          <div className="thread">
            {chat.messages.map((m, i) => {
              const item = state.artefacts.find((x) => x.id === m.artefact);
              return (
                <div className={"turn " + m.role} key={i}>
                  {m.role === "assistant" && (
                    <strong>
                      <Tess
                        phase={
                          newReply && i === chat.messages.length - 1
                            ? "reply"
                            : "ready"
                        }
                      />{" "}
                      Tess
                    </strong>
                  )}
                  {m.proposal && (
                    <div className="agentDraft">
                      <small>{m.proposal.model} · Proposal for review</small>
                      {m.proposal.constraint && (
                        <p>
                          <b>Shopper constraint</b>
                          {m.proposal.constraint}
                        </p>
                      )}
                      <p>
                        <b>Hypothesis</b>
                        {m.proposal.hypothesis}
                      </p>
                      <p>
                        <b>Evidence to check</b>
                        {m.proposal.check}
                      </p>
                      <p>
                        <b>Hypothetical exclusion</b>
                        {m.proposal.counterexample}
                      </p>
                    </div>
                  )}
                  <p>{m.text}</p>
                  {m.role === "assistant" &&
                    i === chat.messages.length - 1 &&
                    chat.context && <WorkingContext chat={chat} />}
                  {item && (
                    <button
                      className="openOutput"
                      onClick={() => openItem(item)}
                    >
                      <FileText />
                      <span>
                        {item.name}
                        <small>{kind(item)}</small>
                      </span>
                      <ChevronRight />
                    </button>
                  )}
                </div>
              );
            })}
            {!standalone && workspace.access?.validate !== false && (
              <ClaimCheck
                key={state.revision}
                inputs={chat.plan?.inputs}
                validate={validate}
                state={state}
                remember={remember}
              />
            )}
            <div ref={end} />
          </div>
          <div className="reply">
            <div>
              <button
                disabled={workspace.access?.prepare === false}
                onClick={openPlanner}
              >
                <FileText /> Review plan
              </button>
              {!workspace.access && (
                <button onClick={newChat}>
                  <Plus /> New chat
                </button>
              )}
              {!standalone && workspace.access?.prepare !== false && (
                <button onClick={startNewChatHere}>New chat in project</button>
              )}
            </div>
            {error && <p role="alert">{error}</p>}
            {canSend
              ? composer
              : workspace.access?.prepare && (
                  <p role="status">
                    This chat’s method is no longer available. Start a new chat
                    to use an enabled method.
                  </p>
                )}
          </div>
        </>
      )}
    </div>
  );
}
