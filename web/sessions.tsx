import { scopeHeaders } from "./scope";
import { useEffect, useState } from "react";
import "./sessions.css";
import { Interruptions, type SwitchProps } from "./interruptions";

export const sessionTitle = "Sessions";
const t = {
  activity: "Activity",
  current: "In progress",
  new: "Start a new session",
  resume: "Resume",
  start: "Start session",
  pause: "Save & pause",
  save: "Save progress",
  recent: "Resume packets",
  history: "Session history",
  version: "Context pack version",
  none: "No pack selected",
  gap: "Saved evidence unavailable",
  required:
    "Enter an objective and next action. Add a stopping point before pausing to switch activities.",
  invalid: "Check the activity and required fields.",
  pauseFirst: "Pause the active session in its own project scope first.",
  stale: "Session or pack changed. Copy unsaved edits before reloading.",
  error:
    "Could not verify the save. Retry or reload to check the last saved state.",
  saved: "Saved locally",
  unsaved: "Unsaved changes",
  later: "Newer pack versions available",
  note: "Saved evidence only. Live sources have not been checked.",
  empty: "No evidence in this version",
  loading: "Loading sessions…",
  retry: "Reload saved state",
  unavailable: "Cannot load sessions.",
  unknown: "Not recorded",
  evidence: "Pinned evidence",
  changed: "Knowledge revisions since this packet",
  failed: "Could not load pack history.",
  paused: "Paused",
  started: "Started",
  resumed: "Resumed",
  updated: "Progress saved",
  archived: "Archived",
  replace: "Discard the unsaved new session and resume this packet?",
};
const fields = {
  stopping: "Stopping point",
  next_action: "Next action",
  objective: "Objective",
  completed: "Completed work",
  pending: "Pending work",
  decisions: "Decisions",
  problems: "Problems / blockers",
};
type Key = keyof typeof fields;
export type Packet = Record<Key, string> & { version: number | null };
export type Entry = {
  seq: number;
  action: "start" | "resume" | "save" | "pause";
  activity: string;
  recorded: string;
  packet: Packet;
};
type Context = {
  packs: { activity: string; version: number; revisions: number[] }[];
  items: {
    activity: string;
    rev: number;
    kind: string;
    text: string;
    approved_at: string;
    source: string;
    archived: number;
  }[];
};
const initial: Packet = {
  stopping: "",
  objective: "",
  next_action: "",
  completed: "",
  pending: "",
  decisions: "",
  problems: "",
  version: null,
};
const keys = Object.keys(fields) as Key[];
const events = {
  start: t.started,
  resume: t.resumed,
  save: t.updated,
  pause: t.paused,
};
async function request(path: string, body?: object) {
  const r = await fetch("/api/" + path, {
    method: body ? "POST" : "GET",
    headers: scopeHeaders,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw r.status;
  return r.json();
}
export function Sessions({
  tasks,
  switchTask,
  pickTask,
  open,
  format,
  onOpen,
}: SwitchProps & {
  open: boolean;
  format: Intl.DateTimeFormat;
  onOpen: () => void;
}) {
  const [entries, setEntries] = useState<Entry[] | null>(null);
  const [context, setContext] = useState<Context | null>(null);
  const [name, setName] = useState("");
  const [draft, setDraft] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  const [historyOpen, setHistoryOpen] = useState(false);
  const last = entries?.[0];
  const active = last?.action === "pause" ? undefined : last;
  function accept(rows: Entry[]) {
    setEntries(rows);
    const current = rows[0]?.action === "pause" ? undefined : rows[0];
    setName(current?.activity ?? "");
    setDraft(current?.packet ?? initial);
  }
  useEffect(() => {
    request("sessions")
      .then(accept)
      .catch(() => setStatus(t.unavailable));
  }, []);
  useEffect(() => {
    if (!open) return;
    let cancelled = false;
    request("context")
      .then((data) => {
        if (!cancelled) setContext(data);
      })
      .catch(() => {
        if (!cancelled) setContext(null);
      });
    return () => {
      cancelled = true;
    };
  }, [open]);
  async function submit(action: Entry["action"], activity = name) {
    setBusy(true);
    setStatus("");
    try {
      accept(
        await request("sessions", {
          action,
          activity,
          packet: action === "resume" ? undefined : draft,
          previous: last?.seq ?? 0,
          approved: true,
        }),
      );
      setStatus(t.saved);
    } catch (e) {
      setStatus(
        e === 423
          ? t.pauseFirst
          : e === 409
            ? t.stale
            : e === 422
              ? t.invalid
              : t.error,
      );
    } finally {
      setBusy(false);
    }
  }
  if (!open)
    return active ? (
      <button className="focus-line" onClick={onOpen}>
        {t.current} · <bdi>{active.activity}</bdi> ·{" "}
        <bdi>{active.packet.objective}</bdi> →{" "}
        <bdi>{active.packet.next_action}</bdi>
      </button>
    ) : null;
  if (!entries)
    return (
      <p>
        {status || t.loading}
        {status && (
          <button onClick={() => window.location.reload()}>{t.retry}</button>
        )}
      </p>
    );
  const versions = (activity: string) =>
    context?.packs.filter((p) => p.activity === activity) ?? [];
  const pauses = entries.filter((e) => e.action === "pause");
  const recent = pauses.filter(
    (e, i) => pauses.findIndex((x) => x.activity === e.activity) === i,
  );
  function packet(e: Entry) {
    const v = e.packet.version;
    const pack = versions(e.activity).find((p) => p.version === v);
    const newer = versions(e.activity).filter(
      (p) => v !== null && p.version > v,
    );
    const changes =
      context?.items.filter(
        (i) => i.activity === e.activity && i.approved_at > e.recorded,
      ) ?? [];
    return (
      <>
        <time>{format.format(new Date(e.recorded))}</time>
        {keys.map((k) => (
          <p key={k}>
            <strong>{fields[k]}</strong>
            <br />
            <bdi>{e.packet[k] || t.unknown}</bdi>
          </p>
        ))}
        {v === null ? (
          <p>{t.none}</p>
        ) : (
          <details>
            <summary>
              {t.evidence} · v{v}
            </summary>
            {!pack
              ? t.gap
              : !pack.revisions.length
                ? t.empty
                : pack.revisions.map((rev) => {
                    const item = context?.items.find(
                      (i) => i.rev === rev && i.activity === e.activity,
                    );
                    return (
                      <p key={rev}>
                        {item ? (
                          <>
                            <bdi>
                              {item.kind} #{rev}
                            </bdi>{" "}
                            · <bdi>{item.text}</bdi>
                            <code>{item.source}</code>
                          </>
                        ) : (
                          t.gap
                        )}
                      </p>
                    );
                  })}
          </details>
        )}
        <small>{context ? t.note : t.failed}</small>
        {newer.length > 0 && (
          <p>
            {t.later} · {newer.map((p) => "v" + p.version).join(", ")}
          </p>
        )}
        {changes.length > 0 && (
          <details>
            <summary>
              {t.changed} ({changes.length})
            </summary>
            {changes.map((i) => (
              <p key={i.rev}>
                {i.kind} #{i.rev} · {i.archived ? t.archived + " · " : ""}
                <bdi>{i.text}</bdi>
              </p>
            ))}
          </details>
        )}
      </>
    );
  }
  const complete = !!(
    name.trim() &&
    draft.objective.trim() &&
    draft.next_action.trim()
  );
  return (
    <fieldset className="core sessions" disabled={busy}>
      <h1>{sessionTitle}</h1>
      {status && <p role="status">{status}</p>}
      <Interruptions
        key={last?.seq ?? 0}
        {...{
          active,
          entries,
          draft,
          tasks,
          switchTask,
          pickTask,
          format,
          request,
        }}
        lock={setBusy}
        switched={(rows) => {
          accept(rows);
          setStatus(t.saved);
        }}
      />
      {!active && recent.length > 0 && (
        <>
          <h2>{t.recent}</h2>
          {recent.map((e) => (
            <article key={e.seq}>
              <h3 dir="auto">{e.activity}</h3>
              {packet(e)}
              <button
                className="save"
                onClick={() => {
                  if ((name || draft !== initial) && !window.confirm(t.replace))
                    return;
                  void submit("resume", e.activity);
                }}
              >
                {t.resume} · <bdi>{e.activity}</bdi>
              </button>
            </article>
          ))}
        </>
      )}
      <section className="box" onChange={() => setStatus(t.unsaved)}>
        <h2>
          {active ? (
            <>
              {t.current} · <bdi>{name}</bdi>
            </>
          ) : (
            t.new
          )}
        </h2>
        {active && (
          <details>
            <summary>{t.saved}</summary>
            {packet(active)}
          </details>
        )}
        <p>{t.required}</p>
        <div className="selectors">
          {!active && (
            <label>
              {t.activity}
              <input
                dir="auto"
                list="activities"
                maxLength={120}
                value={name}
                onChange={(e) => {
                  setName(e.target.value);
                  setDraft({ ...draft, version: null });
                }}
              />
              <datalist id="activities">
                {[...new Set(context?.items.map((i) => i.activity))].map(
                  (a) => (
                    <option key={a} value={a} />
                  ),
                )}
              </datalist>
            </label>
          )}
          <label>
            {t.version}
            <select
              aria-label={t.version}
              value={draft.version ?? ""}
              onChange={(e) =>
                setDraft({ ...draft, version: Number(e.target.value) || null })
              }
            >
              <option value="">{t.none}</option>
              {draft.version &&
                !versions(name).some((p) => p.version === draft.version) && (
                  <option value={draft.version}>
                    {t.gap} · v{draft.version}
                  </option>
                )}
              {versions(name).map((p) => (
                <option key={p.version} value={p.version}>
                  v{p.version}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="packet-grid">
          {(
            [
              "objective",
              "next_action",
              "stopping",
              "completed",
              "pending",
              "decisions",
              "problems",
            ] as Key[]
          ).map((k) => (
            <label key={k}>
              {fields[k]}
              <textarea
                dir="auto"
                maxLength={4000}
                value={draft[k]}
                onChange={(e) => setDraft({ ...draft, [k]: e.target.value })}
              />
            </label>
          ))}
        </div>
        <div className="actions">
          <button
            disabled={!complete}
            className="save"
            onClick={() => submit(active ? "save" : "start")}
          >
            {active ? t.save : t.start}
          </button>
          {active && (
            <button
              disabled={!complete || !draft.stopping.trim()}
              onClick={() => submit("pause")}
            >
              {t.pause}
            </button>
          )}
        </div>
      </section>
      {!!entries.length && (
        <details onToggle={(event) => setHistoryOpen(event.currentTarget.open)}>
          <summary>
            {t.history} ({entries.length})
          </summary>
          {historyOpen &&
            entries.map((e) => (
              <details key={e.seq}>
                <summary>
                  {events[e.action]} · <bdi>{e.activity}</bdi> ·{" "}
                  {format.format(new Date(e.recorded))}
                </summary>
                {packet(e)}
              </details>
            ))}
        </details>
      )}
    </fieldset>
  );
}
