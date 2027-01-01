import { useEffect, useRef, useState } from "react";
import "./interpretation.css";

const categories = {
  unknown: "Unclassified",
  bug: "Possible bug",
  request: "Work request",
  question: "Question",
  note: "Note",
  idea: "Idea",
};
const outcomes = {
  confirmed: "Confirmed",
  deferred: "Deferred",
  rejected: "Rejected",
};
const labels = {
  project: "Project or activity",
  topics: "Topics",
  action: "Suggested action",
  reporter: "Reported by",
  timing: "Timing note",
};
const limits = {
  project: 120,
  topics: 500,
  action: 1000,
  reporter: 120,
  timing: 200,
};
const t = {
  interpret: "Interpret",
  resume: "Continue review",
  revise: "Revise classification",
  category: "Category",
  title: "Review interpretation",
  help: "Review the local suggestion. Decisions keep your edits in history. Cancel discards unsaved edits. No tasks, priorities, knowledge or sessions change.",
  matches: "Matched text",
  none: "No clear cues. Fill in what you know.",
  unknown: "Unknown",
  gaps: "Deadline and existing task match are unknown. Timing notes do not schedule work.",
  confirm: "Confirm classification",
  defer: "Defer",
  reject: "Reject",
  cancel: "Cancel",
  history: "Review history",
  failed:
    "Save unconfirmed. Keep this review open and retry the same decision.",
  stale:
    "A newer decision exists. Copy your edits and reload before reviewing again.",
  invalid: "Check the category and field lengths.",
  load: "Review history unavailable. Reload to retry.",
  investigate: "Investigate and fix",
  inspect: "Investigate",
  fix: "Fix",
  review: "Review",
};
type Category = keyof typeof categories;
type Outcome = keyof typeof outcomes;
type Key = keyof typeof labels;
type Fields = { category: Category } & Record<Key, string>;
type Entry = {
  id: string;
  capture: string;
  outcome: Outcome;
  recorded: string;
  fields: Fields;
};
const keys = Object.keys(labels) as Key[];
const base = "/api/interpretations";
const headers = { "X-Forest": "1" };

// Run only when the user opens a new review. Preserve matched source spelling.
function suggest(text: string) {
  const cues: string[] = [];
  function match(pattern: RegExp) {
    const value = text.match(pattern)?.[0] ?? "";
    if (value) cues.push(value);
    return value;
  }
  const project = match(
    /(?:\bproject|\u067e\u0631\u0648\u0698\u0647)\s+[\p{L}\p{N}][\p{L}\p{N}\p{M}_\u200c-]*/iu,
  );
  const topics = [
    match(/\bback[ -]?end\b|\u0628\u06a9[ \u200c]?\u0627\u0646\u062f/iu),
    match(
      /\bfront[ -]?end\b|\u0641\u0631\u0627\u0646\u062a[ \u200c]?\u0627\u0646\u062f/iu,
    ),
    match(/\bethernet\b/iu),
    match(/\bdma\b/iu),
  ]
    .filter(Boolean)
    .join(", ");
  const bug = match(
    /\b(?:bug|incorrect|broken|error|fails?|not working)\b|\u062e\u0637\u0627|\u0627\u0634\u062a\u0628\u0627\u0647|\u062e\u0631\u0627\u0628/iu,
  );
  const inspect = match(
    /\b(?:inspect|investigate|check)\b|\u0628\u0631\u0631\u0633\u06cc/iu,
  );
  const fix = match(
    /\b(?:fix|repair)\b|\u0631\u0641\u0639|\u0627\u0635\u0644\u0627\u062d/iu,
  );
  const request = match(
    /\b(?:please|request|review)\b|\u0644\u0637\u0641\u0627|\u062f\u0631\u062e\u0648\u0627\u0633\u062a/iu,
  );
  const question = match(/[?\u061f]/u);
  const timing = match(
    /\b(?:soon|asap|next week|tomorrow)\b|\u0628\u0647[ \u200c]?\u0632\u0648\u062f\u06cc|\u0647\u0641\u062a\u0647 \u0622\u06cc\u0646\u062f\u0647/iu,
  );
  const reporter = match(
    /\b(?:manager|supervisor)(?=\s*(?:asked|said|:))|\u0645\u062f\u06cc\u0631\u0645(?=\s+\u06af\u0641\u062a)/iu,
  );
  const fields: Fields = {
    category: bug
      ? "bug"
      : question
        ? "question"
        : request || inspect || fix
          ? "request"
          : "unknown",
    project: project.length <= 120 ? project : "",
    topics,
    reporter,
    timing,
    action:
      inspect && fix
        ? t.investigate
        : inspect
          ? t.inspect
          : fix
            ? t.fix
            : bug || request
              ? t.review
              : "",
  };
  return { fields, cues };
}

export function useInterpretations() {
  const [history, setHistory] = useState<Record<string, Entry[]> | null>(null);
  const [failed, fail] = useState(false);
  useEffect(() => {
    async function load() {
      const response = await fetch(base, { headers });
      if (!response.ok) throw Error();
      const index: Record<string, Entry[]> = {};
      for (const row of (await response.json()) as Entry[])
        (index[row.capture] ??= []).push(row);
      setHistory(index);
    }
    void load().catch(() => fail(true));
  }, []);
  return {
    history,
    warning: failed ? t.load : "",
    saved: (id: string, rows: Entry[]) =>
      setHistory((old) => ({ ...old, [id]: rows })),
  };
}

export function Interpretation({
  item,
  rows,
  format,
  saved,
}: {
  item: { id: string; text: string };
  rows: Entry[];
  format: Intl.DateTimeFormat;
  saved: (id: string, rows: Entry[]) => void;
}) {
  const last = rows[0];
  const confirmed = last?.outcome === "confirmed";
  const [draft, setDraft] = useState<Fields>();
  const [cues, setCues] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const retry = useRef<{ id: string; outcome: Outcome } | null>(null);
  function begin() {
    const prior = last && last.outcome !== "rejected";
    const initial = prior
      ? { fields: last.fields, cues: [] }
      : suggest(item.text);
    setCues(initial.cues);
    setDraft(initial.fields);
    setError("");
    retry.current = null;
  }
  function change(update: Partial<Fields>) {
    setDraft({ ...draft!, ...update });
    setError("");
    retry.current = null;
  }
  async function decide(outcome: Outcome) {
    setBusy(true);
    setError("");
    if (retry.current?.outcome !== outcome)
      retry.current = { id: crypto.randomUUID(), outcome };
    try {
      const response = await fetch(base + "/" + item.id, {
        method: "POST",
        headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({
          ...retry.current,
          previous: last?.id ?? null,
          fields: draft,
        }),
        signal: AbortSignal.timeout(10000),
      });
      if (!response.ok) {
        setError(
          response.status === 409
            ? t.stale
            : response.status === 422
              ? t.invalid
              : t.failed,
        );
        return;
      }
      saved(item.id, await response.json());
      setDraft(undefined);
    } catch {
      setError(t.failed);
    } finally {
      setBusy(false);
    }
  }
  return (
    <section className="interpretation core">
      {!draft && (
        <section className="actions">
          <button onClick={begin}>
            {confirmed
              ? t.revise
              : last?.outcome === "deferred"
                ? t.resume
                : t.interpret}
          </button>
          <small>
            {last ? outcomes[last.outcome] + " · " : ""}
            {confirmed ? categories[last.fields.category] : categories.unknown}
          </small>
          {confirmed && <bdi>{last.fields.project}</bdi>}
        </section>
      )}
      {draft && (
        <fieldset className="core review-capture" disabled={busy}>
          <h3>{t.title}</h3>
          <bdi>{t.help}</bdi>
          {(!last || last.outcome === "rejected") && (
            <aside>
              {cues.length ? (
                <>
                  {t.matches} ·{" "}
                  {cues.map((c, i) => (
                    <bdi key={i}>{c}</bdi>
                  ))}
                </>
              ) : (
                t.none
              )}
            </aside>
          )}
          <section className="packet-fields">
            <label>
              {t.category}
              <select
                aria-label={t.category}
                value={draft.category}
                onChange={(e) =>
                  change({ category: e.target.value as Category })
                }
              >
                {Object.entries(categories).map(([v, label]) => (
                  <option key={v} value={v}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            {keys.map((k) => (
              <label key={k}>
                {labels[k]}
                <input
                  dir="auto"
                  placeholder={t.unknown}
                  maxLength={limits[k]}
                  value={draft[k]}
                  onChange={(e) => change({ [k]: e.target.value })}
                />
              </label>
            ))}
          </section>
          <aside dir="auto">{t.gaps}</aside>
          {error && <aside role="alert">{error}</aside>}
          <section className="actions">
            <button
              className="save"
              onClick={() => decide("confirmed")}
              disabled={draft.category === "unknown"}
            >
              {t.confirm}
            </button>
            {!confirmed && (
              <>
                <button onClick={() => decide("deferred")}>{t.defer}</button>
                <button onClick={() => decide("rejected")}>{t.reject}</button>
              </>
            )}
            <button onClick={() => setDraft(undefined)}>{t.cancel}</button>
          </section>
        </fieldset>
      )}
      {last && (
        <details>
          <summary>
            {t.history} ({rows.length})
          </summary>
          {rows.map((r) => (
            <section key={r.id}>
              <time>{format.format(new Date(r.recorded))}</time>
              <strong>
                {outcomes[r.outcome]} · {categories[r.fields.category]}
              </strong>
              {keys.map(
                (k) =>
                  r.fields[k] && (
                    <section key={k}>
                      {labels[k]} · <bdi>{r.fields[k]}</bdi>
                    </section>
                  ),
              )}
            </section>
          ))}
        </details>
      )}
    </section>
  );
}
