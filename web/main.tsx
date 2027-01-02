import { createRoot } from "react-dom/client";
import { useEffect, useRef, useState } from "react";
import { AiDesk } from "./ai-desk";
import { Dashboard } from "./dashboard";
import { ExecutionState } from "./execution-state";
import { LinkedKnowledge } from "./linked-knowledge";
import { Readiness } from "./readiness";
import t from "./en";
import { ContextDesk, labels } from "./context";
import { Sources, words } from "./sources";
import { Sessions, sessionTitle } from "./sessions";
import { Interpretation, useInterpretations } from "./interpretation";
import { EntityLinks } from "./entities";
import { useTasks } from "./tasks";
import "./style.css";

type Item = { id: string; text: string; created_at: string; origin: string };
const url = "/api/captures";
const headers = { "X-Forest": "1" };

function Hills() {
  return (
    <svg className="hills" viewBox="0 0 300 110" aria-hidden="true">
      <circle cx="207" cy="40" r="29" fill="#edb955" />
      <path d="M0 108 Q70 71 112 72 T202 60 T300 45 V110 H0" fill="#c6d6c6" />
      <path d="M28 110 Q86 78 152 85 T300 60 V110" fill="#89ad98" />
      {[82, 100, 119, 145, 159, 192, 218, 237, 254, 272, 287].map((x, i) => (
        <path
          key={x}
          transform={`translate(${x} 104) scale(${((i % 3) + 2) * 0.12 + i * 0.055})`}
          d="M0 -70 L-10 -40 H-6 L-15 -18 H-10 L-19 0 H19 L10 -18 H15 L6 -40 H10Z"
          fill={i % 2 ? "#376b58" : "#52816c"}
        />
      ))}
      <path d="M40 110 Q207 100 300 78 V110" fill="#183f35" />
    </svg>
  );
}
function App() {
  const interpretations = useInterpretations();
  const [knowledgeVersion, updateKnowledge] = useState(0);
  const [sessions, showSessions] = useState(false);
  const [switchTask, pickTask] = useState("");
  function openSessions() {
    setDesk(false);
    setSource("");
    showSources(false);
    showSessions(true);
  }
  const [sources, showSources] = useState(false);
  const [desk, setDesk] = useState(false);
  const [source, setSource] = useState("");
  const [items, setItems] = useState<Item[]>([]);
  const [text, setText] = useState("");
  const [rtl, setRtl] = useState(false);
  const [locale, setLocale] = useState("en");
  const [load, setLoad] = useState(t.loading);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const draft = useRef<string | null>(null);
  const field = useRef<HTMLTextAreaElement>(null);
  const sequence = useRef(0);
  const tooLong = Array.from(text).length > 50000;
  async function refresh() {
    const ticket = ++sequence.current;
    setLoad(t.loading);
    try {
      const res = await fetch(url, { headers });
      if (!res.ok) throw Error();
      const list = await res.json();
      if (ticket === sequence.current) {
        setItems(list);
        setLoad("");
      }
    } catch {
      if (ticket === sequence.current) setLoad(t.loadError);
    }
  }
  useEffect(() => {
    void refresh();
  }, []);
  async function save() {
    if (busy || !text.trim() || tooLong) return;
    setBusy(true);
    setStatus("");
    try {
      draft.current ??= crypto.randomUUID();
      const res = await fetch(url, {
        method: "POST",
        headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({ id: draft.current, text }),
        signal: AbortSignal.timeout(10000),
      });
      if (res.status === 409) {
        setStatus(t.conflict);
        return;
      }
      if (res.status === 422) {
        setStatus(t.invalid);
        return;
      }
      if (!res.ok) throw Error();
      const item: Item = await res.json();
      setItems((old) => [item, ...old.filter((i) => i.id !== item.id)]);
      setText("");
      draft.current = null;
      setStatus(t.saved);
      void refresh();
    } catch {
      setStatus(t.failed);
    } finally {
      setBusy(false);
      field.current?.focus();
    }
  }
  const format = new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeStyle: "short",
  });
  const tasks = useTasks(items, format, locale, (id) => {
    pickTask(id);
    openSessions();
    window.scrollTo(0, 0);
  });
  return (
    <div dir={rtl ? "rtl" : "ltr"}>
      <header>
        <nav>
          <strong>
            <svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true">
              <rect width="32" height="32" rx="9" fill="#194e40" />
              <path d="M6 22 13 8 20 22H16L21 12 27 24H6" fill="#c6e7ab" />
            </svg>
            FoReSt
          </strong>
          <span className="local">{t.local}</span>
          <select
            aria-label={t.locale}
            value={locale}
            onChange={(e) => setLocale(e.target.value)}
          >
            <option value="en">
              {t.locale}: {t.english}
            </option>
            <option value="fa">
              {t.locale}: {t.persian}
            </option>
          </select>
          <button aria-label={t.layout} onClick={() => setRtl(!rtl)}>
            {rtl ? "RTL" : "LTR"}
          </button>
        </nav>
      </header>
      <main>
        {tasks.scope}
        <div className="views">
          <button
            aria-pressed={!desk && !sources && !sessions}
            onClick={() => {
              showSessions(false);
              showSources(false);
              setDesk(false);
              setSource("");
            }}
          >
            {t.title}
          </button>
          <button
            aria-pressed={desk}
            onClick={() => {
              showSessions(false);
              showSources(false);
              setDesk(true);
            }}
          >
            {labels.context}
          </button>
          <AiDesk
            format={format}
            onKnowledge={() => {
              void refresh();
              updateKnowledge((v) => v + 1);
            }}
          />
          <button
            aria-pressed={sources}
            onClick={() => {
              showSessions(false);
              setDesk(false);
              setSource("");
              showSources(true);
            }}
          >
            {words.title}
          </button>
          <button aria-pressed={sessions} onClick={openSessions}>
            {sessionTitle}
          </button>
          {tasks.launcher}
          <LinkedKnowledge format={format} />
          <ExecutionState format={format} />
          <Readiness format={format} />
          <Dashboard format={format} />
        </div>
        {tasks.dialog}
        <Sessions
          open={sessions}
          format={format}
          onOpen={openSessions}
          tasks={tasks.current}
          switchTask={switchTask}
          pickTask={pickTask}
        />
        {sessions ? null : sources ? (
          <Sources format={format} refresh={refresh} captures={items} />
        ) : desk ? (
          <ContextDesk
            knowledgeVersion={knowledgeVersion}
            captures={items}
            source={source}
            format={format}
            back={() => {
              setDesk(false);
              setSource("");
            }}
          />
        ) : (
          <>
            <section className="intro">
              <Hills />
              <h1>{t.title}</h1>
              <p>
                <bdi>{t.intro}</bdi>
              </p>
            </section>
            <div className="box">
              <textarea
                ref={field}
                dir="auto"
                aria-label={t.text}
                value={text}
                readOnly={busy}
                placeholder={t.placeholder}
                onChange={(e) => {
                  setText(e.target.value);
                  draft.current = null;
                  setStatus("");
                }}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
                    e.preventDefault();
                    void save();
                  }
                }}
              />
              <footer>
                <span>{t.activity}</span>
                <kbd dir="ltr">{t.shortcut}</kbd>
                <button
                  className="save"
                  disabled={busy || !text.trim() || tooLong}
                  onClick={save}
                >
                  {busy ? t.saving : status === t.failed ? t.retry : t.save}
                </button>
              </footer>
            </div>
            <div
              dir="auto"
              role="status"
              className={status === t.saved ? "ok" : "error"}
            >
              {tooLong ? t.long : status}
            </div>
            <h2>
              {t.inbox} <small>{items.length}</small>
            </h2>
            {interpretations.warning && (
              <p role="alert">{interpretations.warning}</p>
            )}
            {load && (
              <p dir="auto">
                {load}{" "}
                {load === t.loadError && (
                  <button onClick={refresh}>{t.reload}</button>
                )}
              </p>
            )}
            {!load && !items.length && (
              <div className="empty">
                <svg
                  width="40"
                  height="40"
                  viewBox="0 0 40 40"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                  aria-hidden="true"
                >
                  <path d="M4 23 10 9H30L36 23V32H4ZM4 23H14L17 26H23L26 23H36" />
                </svg>
                <b>{t.empty}</b>
                <bdi>{t.hint}</bdi>
              </div>
            )}
            {items.map((item) => (
              <article key={item.id}>
                <div>
                  <span className="locator" dir="auto">
                    {item.origin === "quick_capture" ? (
                      t.origin
                    ) : (
                      <>
                        {words.evidenceLabel(item.origin)}
                        <br />
                        {item.origin}
                      </>
                    )}
                  </span>
                  <time dateTime={item.created_at} dir="auto">
                    {format.format(new Date(item.created_at))}
                  </time>
                </div>
                <p dir="auto">{item.text}</p>
                {item.origin === "quick_capture" && interpretations.history && (
                  <Interpretation
                    item={item}
                    rows={interpretations.history[item.id] ?? []}
                    format={format}
                    saved={interpretations.saved}
                  />
                )}
                {tasks.controls(item, interpretations.history?.[item.id]?.[0])}
                {item.origin === "quick_capture" && (
                  <EntityLinks capture={item.id} format={format} />
                )}
                <button
                  className="link"
                  onClick={() => {
                    setSource(item.id);
                    setDesk(true);
                    window.scrollTo(0, 0);
                  }}
                >
                  {labels.add}
                </button>
              </article>
            ))}
          </>
        )}
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
