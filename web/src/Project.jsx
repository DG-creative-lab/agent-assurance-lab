import ClaimCheck from "./ClaimCheck";
import React, { useState, useEffect, useRef } from "react";
import {
  ArrowUp,
  ArrowUpRight,
  ChevronRight,
  Download,
  FileText,
  FolderOpen,
  MessageSquareText,
  Paperclip,
  Pencil,
  Plus,
  Settings2,
  X,
} from "lucide-react";
import "./project.css";
import { Tess } from "./Identity";
import { ModelPicker } from "./Connection";

const stamp = (value) =>
  new Date(value).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
const kind = (item) =>
  item.kind === "plan"
    ? item.data.inputs.entry === "brief"
      ? "Campaign plan"
      : "Investigation plan"
    : "Investigation brief";

export function EditDialog({ type, initial, close, submit }) {
  const dialog = useRef(null),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  useEffect(() => {
    dialog.current.showModal();
  }, []);
  async function save(e) {
    e.preventDefault();
    setBusy(true);
    try {
      await submit(Object.fromEntries(new FormData(e.currentTarget)));
      close();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }
  return (
    <dialog ref={dialog} onCancel={close} aria-label={type}>
      <form onSubmit={save}>
        <header>
          <h3>{type}</h3>
          <button type="button" onClick={close} aria-label="Close">
            <X />
          </button>
        </header>
        <div className="body">
          <label>
            {type === "Rename chat" ? "Chat name" : "Project name"}
            <input
              autoFocus
              required
              maxLength={120}
              name="name"
              defaultValue={initial?.name || ""}
              placeholder={
                type === "Rename chat"
                  ? "Chat title"
                  : "e.g. Coffee discovery · UK"
              }
            />
          </label>
          {type !== "Rename chat" && (
            <>
              <label>
                Project context
                <textarea
                  name="instructions"
                  rows={6}
                  maxLength={4000}
                  defaultValue={initial?.instructions || ""}
                  placeholder={
                    "Product: House Decaf\nMarket: UK\nAudience: Original machine owners"
                  }
                />
              </label>
              <p>
                New chats use labelled fields as starting assumptions. Include
                Product, Market, Audience, Need, Restriction, Source or SKU.
                Only use public or sanitised information.
              </p>
            </>
          )}
          {error && <p role="alert">{error}</p>}
        </div>
        <footer>
          <button type="button" onClick={close}>
            Cancel
          </button>
          <button className="accent" disabled={busy}>
            {type === "New project" ? "Create project" : "Save changes"}
          </button>
        </footer>
      </form>
    </dialog>
  );
}

function Library({
  state,
  tab,
  goTab,
  openChat,
  openItem,
  pin,
  reuse,
  upload,
  save,
  example,
}) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [preview, inspect] = useState(null);
  async function addFile(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    setError("");
    try {
      if (file.size > 250000) throw Error("Use a file under 250 KB.");
      const text = new TextDecoder("utf-8", { fatal: true }).decode(
        await file.arrayBuffer(),
      );
      await upload({ name: file.name, text });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  const groups = [
    ["chats", "Chats", state.chats],
    ["files", "Knowledge files", state.files],
    ["artefacts", "Artefacts", state.artefacts],
  ];
  return (
    <section className="library">
      <div className="ptabs">
        {groups.map(([k, label, items]) => (
          <button key={k} aria-pressed={tab === k} onClick={() => goTab(k)}>
            {label} <span>{items.length}</span>
          </button>
        ))}
      </div>
      {tab === "chats" && (
        <>
          {state.chats.map((c) => (
            <button
              className="libraryRow"
              key={c.id}
              onClick={() => openChat(c.id)}
            >
              <MessageSquareText />
              <b>{c.name}</b>
              <small>{stamp(c.updated)}</small>
              <ChevronRight />
            </button>
          ))}
          {!state.chats.length && (
            <p className="quiet">
              Start a chat above. Your conversations will stay in this project.
            </p>
          )}
          {example && (
            <button className="demoLink" onClick={example}>
              <FileText /> Explore the published Surface Pro case{" "}
              <ArrowUpRight />
            </button>
          )}
        </>
      )}
      {tab === "files" && (
        <>
          <div className="libraryIntro">
            <p>
              Attach one file to a new chat. The local planner reads labelled
              fields from text or JSON. Other content is for reference.
            </p>
            <label className="upload">
              <Plus /> {busy ? "Adding…" : "Add file"}
              <input
                type="file"
                aria-label="Add file"
                disabled={busy}
                onChange={addFile}
                accept=".md,.txt,.json,.csv"
              />
            </label>
          </div>
          <small>UTF-8 · TXT, MD, CSV or JSON · 250 KB per file</small>
          {error && <p role="alert">{error}</p>}
          {[...state.files].reverse().map((f) => (
            <div key={f.id}>
              <div className="libraryRow">
                <FileText />
                <button
                  className="filename"
                  onClick={() => inspect(preview === f.id ? null : f.id)}
                >
                  {f.name}
                </button>
                <small>{stamp(f.created)}</small>
                <button
                  onClick={() => save(f.name, "text/plain", f.text)}
                  aria-label={"Download " + f.name}
                >
                  <Download />
                </button>
                <button className="useFile" onClick={() => pin(f.id)}>
                  Use in chat
                </button>
              </div>
              {preview === f.id && <pre>{f.text}</pre>}
            </div>
          ))}
        </>
      )}
      {tab === "artefacts" && (
        <>
          {!state.artefacts.length && (
            <p className="quiet">
              Plans and investigation briefs will appear here with a link to
              their original chat.
            </p>
          )}
          {[...state.artefacts].reverse().map((item) => (
            <div className="libraryRow" key={item.id}>
              <FileText />
              <button className="filename" onClick={() => openItem(item)}>
                <span>
                  {item.name}
                  <small>
                    {kind(item)} · {stamp(item.created)}
                  </small>
                </span>
              </button>
              <div className="itemActions">
                {item.kind === "plan" && (
                  <button className="useFile" onClick={() => reuse(item)}>
                    Use in new chat
                  </button>
                )}
                <button onClick={() => openChat(item.chat)}>
                  View chat <ArrowUpRight />
                </button>
              </div>
            </div>
          ))}
        </>
      )}
    </section>
  );
}

function Suggestions({ preview, attach, file, basis, review, busy }) {
  const { route, matches, excluded } = preview;
  return (
    <section className="suggestions" aria-label="Project suggestions">
      <h3>{route.name}</h3>
      <p>{route.reason}</p>
      {matches.length ? (
        <small>
          Related terms help find candidates. Review the passage before using
          it. Ratings reorder matches for this exact question in this project.
          They never attach a source.
        </small>
      ) : (
        <small>
          No matching files or plans. You can continue without them.
        </small>
      )}
      {excluded > 0 && (
        <p className="warning">
          Skipped {excluded} with expired or invalid review dates.
        </p>
      )}
      {matches.map((item) => {
        const selected = item.id === file || item.id === basis?.id;
        const literal = item.matched.filter(
          (term) => !item.related?.includes(term),
        );
        return (
          <article key={item.id}>
            <div>
              <b>{item.name}</b>
              <small>
                {item.kind === "plan" ? "Plan" : "File"} · {stamp(item.created)}{" "}
                · Search rank {item.rank}
                {literal.length > 0 && " · Matched " + literal.join(", ")}
                {item.related?.length > 0 &&
                  " · Related matches · " + item.related.join(", ")}
              </small>
            </div>
            <button
              type="button"
              className="useFile"
              onClick={() => attach(item, selected)}
            >
              {selected
                ? "Remove"
                : item.kind === "plan"
                  ? "Use plan"
                  : "Use file"}
            </button>
            <p>
              {item.start > 0 ? "…" : ""}
              {item.excerpt}
            </p>
            <small>
              {item.fields.length
                ? "Fields · " + item.fields.join(", ")
                : "Reference only · no labelled fields"}
            </small>
            <div
              className="matchReview"
              role="group"
              aria-label={"Rate " + item.name}
            >
              {["useful", "insufficient"].map((value) => (
                <button
                  type="button"
                  key={value}
                  disabled={busy}
                  aria-pressed={item.review?.value === value}
                  onClick={() =>
                    review(
                      item.review_key,
                      item.review?.value === value ? null : value,
                    )
                  }
                >
                  {value === "useful" ? "Useful" : "Insufficient"}
                </button>
              ))}
              {item.review && (
                <small>
                  Reviewed {stamp(item.review.at)} · Select again to clear
                </small>
              )}
            </div>
            {item.conflicts.length > 0 && (
              <small className="warning">
                Differs from project settings · {item.conflicts.join(", ")}
              </small>
            )}
          </article>
        );
      })}
    </section>
  );
}

function WorkingContext({ chat }) {
  const { route, origins, characters, limit, prior_messages, revision } =
    chat.context;
  return (
    <details
      className="workingContext"
      onToggle={(e) => {
        if (e.currentTarget.open)
          e.currentTarget.scrollIntoView({ block: "nearest" });
      }}
    >
      <summary>How this plan was prepared</summary>
      <p>
        {route.name} · {route.reason}
      </p>
      <dl>
        {Object.entries(origins).map(([k, origin]) => (
          <div key={k}>
            <dt>{k.replace("_", " ")}</dt>
            <dd>
              {chat.plan.inputs[k]} <small>· {origin}</small>
            </dd>
          </div>
        ))}
      </dl>
      <small>
        {characters.toLocaleString()} of {limit.toLocaleString()} characters ·{" "}
        {route.policy} · project revision {revision}
      </small>
      <p>
        {prior_messages > 0
          ? "The planner used the latest structured fields. All " +
            prior_messages +
            " earlier messages remain available in this chat."
          : "Only selected context and your request informed this draft."}{" "}
        No external tools ran.
      </p>
    </details>
  );
}

export function ProjectView({
  state,
  chat,
  workspace,
  edit,
  send,
  newChat,
  connection,
  standalone,
  fresh,
  suggest,
  reviewMatch,
  validate,
  remember,
  tab,
  goTab,
  openChat,
  openItem,
  upload,
  save,
  example,
  openPlanner,
}) {
  const [message, setMessage] = useState(""),
    [entry, setEntry] = useState("question"),
    [basis, setBasis] = useState(null),
    [file, pin] = useState("");
  const [preview, setPreview] = useState(null);
  const [searchId, startSearch] = useState(0);
  const [newReply, markReply] = useState(false);
  const config = workspace.connection;
  const engine = connection.route || (config.personal ? "personal" : "rules");
  const [method, choose] = useState("auto"),
    [busy, setBusy] = useState(false),
    [error, setError] = useState("");
  const box = useRef(null),
    end = useRef(null);
  const phase = busy === "thinking" || busy === "searching" ? busy : "ready";
  const origin = chat
    ? state.artefacts.find((a) => a.id === chat.basis)
    : basis;
  const doc = state.files.find((d) => d.id === (chat ? chat.file : file));
  useEffect(() => {
    if (chat) end.current?.scrollIntoView({ block: "end" });
  }, [chat]);
  function containsKey() {
    if (!/\bsk-[a-zA-Z0-9_-]{30,512}\b/.test(message)) return false;
    setError(
      config.demo
        ? "Keep API keys out of chat. Use Choose model to connect."
        : "Remove the API key before sending. Configure credentials in the private environment file.",
    );
    return true;
  }
  async function submit(e) {
    e.preventDefault();
    if (!message.trim() || busy || containsKey()) return;
    setBusy("thinking");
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
      setMessage("");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  async function checkContext() {
    if (containsKey()) return;
    setError("");
    startSearch((id) => id + 1);
    setBusy("searching");
    try {
      const result = await suggest({ text: message, method });
      setPreview({ result, message, method, revision: state.revision });
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  async function rateSource(review_key, value) {
    if (busy || !current) return;
    setBusy("reviewing");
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
      setError(err.message);
    } finally {
      setBusy(false);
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
        disabled={!!busy}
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
        onChange={(e) => setMessage(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
            e.preventDefault();
            e.currentTarget.form.requestSubmit();
          }
        }}
      />
      <div className="tools">
        <ModelPicker
          connection={connection}
          config={config}
          source={engine}
          disabled={!!busy}
        />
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
        {!chat && !standalone && (
          <button
            type="button"
            className="checkContext"
            disabled={!!busy || !message.trim()}
            onClick={checkContext}
            aria-busy={busy === "searching"}
          >
            <Tess
              phase={busy === "searching" ? "searching" : "ready"}
              searchId={searchId}
            />
            <span aria-live="polite">
              {busy === "searching" ? "Searching…" : "Find context"}
            </span>
          </button>
        )}
        <button
          className="send"
          disabled={!!busy || !message.trim()}
          aria-label="Send message"
        >
          <ArrowUp />
        </button>
      </div>
      {busy === "thinking" && (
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
                aria-label="Project settings"
              >
                <Settings2 />
              </button>
            </div>
          )}
          {state.instructions && (
            <button
              className="contextSummary"
              onClick={() => edit("Project settings")}
            >
              {state.instructions.split("\n").join(" · ")}
            </button>
          )}
          {composer}
          {current && (
            <Suggestions
              preview={preview.result}
              review={rateSource}
              busy={!!busy}
              file={file}
              basis={basis}
              attach={(item, selected) => {
                if (item.kind === "plan")
                  setBasis(
                    selected
                      ? null
                      : state.artefacts.find((x) => x.id === item.id),
                  );
                else pin(selected ? "" : item.id);
                box.current.focus({ preventScroll: true });
              }}
            />
          )}
          <p className="quiet hint">
            {engine === "rules"
              ? "Offline · Saved on this computer"
              : engine === "personal"
                ? "Personal OpenAI credits · Your request and planning fields go to OpenAI"
                : "Billed to your " +
                  (engine === "openai" ? "OpenAI" : "OpenRouter") +
                  " account"}{" "}
            · Public or sanitised data only
          </p>
          {error && <p role="alert">{error}</p>}
          {!standalone && (
            <ClaimCheck
              key={state.revision}
              validate={validate}
              state={state}
              remember={remember}
            />
          )}
          {!standalone && (
            <Library
              {...{
                state,
                tab,
                goTab,
                openChat,
                openItem,
                upload,
                save,
                example,
              }}
              reuse={(item) => {
                setBasis(item);
                pin("");
                choose(item.data.inputs.method);
                goTab("chats");
                box.current.focus();
                window.scrollTo(0, 0);
              }}
              pin={(id) => {
                pin(id);
                box.current.focus();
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
            {!standalone && (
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
              <button onClick={openPlanner}>
                <FileText /> Review plan
              </button>
              <button onClick={newChat}>
                <Plus /> New chat
              </button>
              {!standalone && (
                <button onClick={fresh}>New chat in project</button>
              )}
            </div>
            {error && <p role="alert">{error}</p>}
            {composer}
          </div>
        </>
      )}
    </div>
  );
}
