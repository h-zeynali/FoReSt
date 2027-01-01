import { useEffect, useState } from "react";
import "./context.css";
import { words } from "./sources";

export const labels = {
  context: "Knowledge & context",
  add: "Add knowledge",
  activity: "Activity",
  kind: "Knowledge type",
  statement: "Statement",
  source: "Original capture",
  unavailable: "Source unavailable",
  cancel: "Cancel",
  approve: "Confirm knowledge",
  update: "Confirm revision",
  revise: "Revise",
  archive: "Archive",
  confirmArchive: "Confirm archive",
  archiveNote:
    "Exclude this item from future builds. Its history and saved versions remain available.",
  hint: "Review the source and statement. Confirming saves this item locally. Only choose Confirmed fact for verified information.",
  preview: "Live preview",
  build: "Review build",
  confirm: "Approve build",
  impact:
    "Save these exact items as a new local version for activity recovery. No AI or external requests. Existing versions stay unchanged.",
  history: "Saved versions",
  compare: "Compare with",
  none: "No comparison",
  added: "Added",
  removed: "Removed",
  changed: "Revised",
  same: "No changes",
  empty: "Open Quick capture and choose Add knowledge on a saved capture.",
  inactive: "No active items. Saved versions remain available.",
  loading: "Loading…",
  error:
    "Could not verify the result. Check the server and reload before retrying.",
  stale: "This view is out of date. Reload and review the latest items.",
  invalid: "Check the activity and statement lengths.",
  reload: "Reload",
  revision: "Revision",
  approved: "Confirmed at",
  versions: "Version",
  before: "Previously",
  saved: "Saved locally",
  newActivity: "Enter or select an activity",
  purpose: "Activity recovery",
  log: "Revision history",
};
const kinds = {
  observation: "Observation",
  fact: "Confirmed fact",
  decision: "Decision",
  event: "Event",
  question: "Open question",
  proposal: "Proposal",
  assumption: "Assumption",
};
type Kind = keyof typeof kinds;
type Capture = { id: string; text: string; created_at: string; origin: string };
type Item = {
  id: string;
  rev: number;
  kind: Kind;
  activity: string;
  text: string;
  source: string;
  approved_at: string;
  archived: number;
};
type Pack = {
  id: number;
  activity: string;
  version: number;
  created_at: string;
  revisions: number[];
};
type Data = { items: Item[]; packs: Pack[] };
const headers = { "X-Forest": "1", "Content-Type": "application/json" };
const base = "/api/context";
const t = labels;
export function ContextDesk({
  knowledgeVersion,
  captures,
  source,
  format,
  back,
}: {
  knowledgeVersion: number;
  captures: Capture[];
  source: string;
  format: Intl.DateTimeFormat;
  back: () => void;
}) {
  const [data, setData] = useState<Data | null>(null);
  const [activity, select] = useState("");
  const [edit, setEdit] = useState<Item | null>(null);
  const [text, setText] = useState(
    captures.find((c) => c.id === source)?.text ?? "",
  );
  const [kind, setKind] = useState<Kind>("observation");
  const [adding, setAdding] = useState(!!source);
  const [archive, setArchive] = useState(false);
  const [review, setReview] = useState(false);
  const [version, setVersion] = useState(0);
  const [compare, setCompare] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  function reset(v = 0) {
    setVersion(v);
    setCompare(Math.max(0, v - 1));
    setReview(false);
    setMessage("");
  }
  async function load() {
    const response = await fetch(base, { headers });
    if (!response.ok) throw Error();
    const state: Data = await response.json();
    setData(state);
    if (!adding) select((a) => a || state.items[0]?.activity || "");
  }
  useEffect(() => {
    setReview(false);
    load().catch(() => setError(t.error));
  }, [knowledgeVersion]);
  async function submit(route: string, payload: object) {
    setBusy(true);
    setMessage("");
    try {
      const res = await fetch(base + route, {
        method: "POST",
        headers,
        body: JSON.stringify({ ...payload, approved: true }),
        signal: AbortSignal.timeout(10000),
      });
      if (!res.ok) {
        setError(
          res.status === 409
            ? t.stale
            : res.status === 422
              ? t.invalid
              : t.error,
        );
        return;
      }
      const result = await res.json();
      await load();
      select(activity.trim());
      setAdding(false);
      setEdit(null);
      setArchive(false);
      reset(result.version);
      setMessage(t.saved);
    } catch {
      setError(t.error);
    } finally {
      setBusy(false);
    }
  }
  if (error)
    return (
      <p role="alert">
        {error}{" "}
        <button onClick={() => window.location.reload()}>{t.reload}</button>
      </p>
    );
  if (!data) return <p>{t.loading}</p>;
  const activities = Array.from(new Set(data.items.map((x) => x.activity)));
  const date = (s: string) => format.format(new Date(s));
  function evidence(id: string) {
    const src = captures.find((c) => c.id === id);
    return (
      <details>
        <summary>
          {t.source} · <bdi>{id.slice(0, 8)}</bdi>
        </summary>
        <code dir="ltr">{id}</code>
        {src ? (
          <>
            <time>{date(src.created_at)}</time>
            {src.origin !== "quick_capture" && (
              <p className="locator" dir="auto">
                {words.evidenceLabel(src.origin)}
                <br />
                {src.origin}
              </p>
            )}
            <p dir="auto">{src.text}</p>
          </>
        ) : (
          t.unavailable
        )}
      </details>
    );
  }
  if (adding || edit)
    return (
      <fieldset className="core box" disabled={busy}>
        <h2>{archive ? t.archive : edit ? t.revise : t.add}</h2>
        {evidence(edit?.source ?? source)}
        <label>
          {t.activity}
          <input
            dir="auto"
            list="activities"
            placeholder={t.newActivity}
            maxLength={120}
            value={activity}
            readOnly={!!edit}
            onChange={(e) => select(e.target.value)}
          />
        </label>
        <datalist id="activities">
          {activities.map((a) => (
            <option key={a} value={a} />
          ))}
        </datalist>
        <label>
          {t.kind}
          <select
            disabled={archive}
            value={kind}
            onChange={(e) => setKind(e.target.value as Kind)}
          >
            {Object.entries(kinds).map(([v, label]) => (
              <option key={v} value={v}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.statement}
          <textarea
            dir="auto"
            value={text}
            readOnly={archive}
            onChange={(e) => setText(e.target.value)}
          />
        </label>
        <p>{archive ? t.archiveNote : t.hint}</p>
        <div className="actions">
          <button onClick={() => (adding ? back() : setEdit(null))}>
            {t.cancel}
          </button>
          <button
            className="save"
            disabled={
              !activity.trim() ||
              !text.trim() ||
              Array.from(text).length > 50000
            }
            onClick={() =>
              submit("/items", {
                id: edit?.id ?? crypto.randomUUID(),
                source: edit?.source ?? source,
                activity: activity.trim(),
                previous: edit?.rev ?? 0,
                kind,
                text,
                archived: archive,
              })
            }
          >
            {archive ? t.confirmArchive : edit ? t.update : t.approve}
          </button>
        </div>
      </fieldset>
    );
  if (!activities.length) return <p className="empty">{t.empty}</p>;
  const history = data.items.filter((x) => x.activity === activity);
  const latest = [...new Map(history.map((x) => [x.id, x])).values()]
    .filter((x) => !x.archived)
    .sort((a, b) =>
      a.kind === b.kind ? (a.id < b.id ? -1 : 1) : a.kind < b.kind ? -1 : 1,
    );
  const packs = data.packs.filter((p) => p.activity === activity);
  const index = new Map(history.map((x) => [x.rev, x]));
  const members = (v: number) =>
    packs.find((p) => p.version === v)?.revisions.map((r) => index.get(r)!) ??
    [];
  const shown = version ? members(version) : latest;
  const prior = members(compare);
  const removed = prior.filter((x) => !shown.some((y) => y.id === x.id));
  function modify(x: Item, remove: boolean) {
    setEdit(x);
    setArchive(remove);
    setKind(x.kind);
    setText(x.text);
    window.scrollTo(0, 0);
  }
  const options = packs.map((p) => (
    <option key={p.id} value={p.version}>
      {t.versions} {p.version} · {date(p.created_at)}
    </option>
  ));
  return (
    <fieldset className="core" disabled={busy}>
      <div className="selectors">
        <label>
          {t.activity}
          <select
            dir="auto"
            disabled={review}
            value={activity}
            onChange={(e) => {
              select(e.target.value);
              reset();
            }}
          >
            {activities.map((a) => (
              <option key={a}>{a}</option>
            ))}
          </select>
        </label>
        <label>
          {t.history}
          <select
            disabled={review}
            value={version}
            onChange={(e) => reset(Number(e.target.value))}
          >
            <option value={0}>{t.preview}</option>
            {options}
          </select>
        </label>
        {packs.length > 0 && (
          <label>
            {t.compare}
            <select
              disabled={review}
              value={compare}
              onChange={(e) => setCompare(Number(e.target.value))}
            >
              <option value={0}>{t.none}</option>
              {options}
            </select>
          </label>
        )}
      </div>
      <h2>
        {version ? t.purpose + " · " + t.versions + " " + version : t.preview}{" "}
        <small>{shown.length}</small>
      </h2>
      {message && <p role="status">{message}</p>}
      {!version &&
        (latest.length > 0 || packs.length > 0) &&
        (review ? (
          <div className="proposal">
            <p>{t.impact}</p>
            <div className="actions">
              <button onClick={() => setReview(false)}>{t.cancel}</button>
              <button
                className="save"
                onClick={() =>
                  submit("/packs", {
                    activity,
                    previous: packs.at(-1)?.version ?? 0,
                    revisions: latest.map((x) => x.rev),
                  })
                }
              >
                {t.confirm}
              </button>
            </div>
          </div>
        ) : (
          <button
            className="save"
            onClick={() => {
              setCompare(0);
              setReview(true);
            }}
          >
            {t.build}
          </button>
        ))}
      {!shown.length && <p>{t.inactive}</p>}
      {compare > 0 &&
        prior.length === shown.length &&
        shown.every((x, i) => prior[i].rev === x.rev) && <p>{t.same}</p>}
      {[...shown, ...removed].map((x) => {
        const old = prior.find((y) => y.id === x.id);
        const gone = removed.includes(x);
        const delta = !compare
          ? ""
          : gone
            ? t.removed
            : !old
              ? t.added
              : old.rev !== x.rev
                ? t.changed
                : "";
        return (
          <article key={x.id}>
            <div>
              <span>
                {kinds[x.kind]} · {t.revision} {x.rev}
              </span>
              {delta && <mark>{delta}</mark>}
            </div>
            <p dir="auto">{x.text}</p>
            {old && delta === t.changed && (
              <blockquote>
                {t.before} · {kinds[old.kind]}
                <p dir="auto">{old.text}</p>
              </blockquote>
            )}
            <time>
              {t.approved} · {date(x.approved_at)}
            </time>
            {evidence(x.source)}
            {!version && !gone && !review && (
              <div className="actions">
                <button onClick={() => modify(x, false)}>{t.revise}</button>
                <button onClick={() => modify(x, true)}>{t.archive}</button>
              </div>
            )}
          </article>
        );
      })}
      {!version && !review && (
        <details>
          <summary>{t.log}</summary>
          {history.map((x) => (
            <article key={x.rev}>
              <b>
                {t.revision} {x.rev} · {kinds[x.kind]}{" "}
                {x.archived ? t.archive : ""}
              </b>
              <p dir="auto">{x.text}</p>
              {evidence(x.source)}
            </article>
          ))}
        </details>
      )}
    </fieldset>
  );
}
