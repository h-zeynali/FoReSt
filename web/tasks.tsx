import { ProjectScope, projectId } from "./scope";
import { useEffect, useMemo, useRef, useState } from "react";
import "./tasks.css";
import { useProjects, reference, type ProjectRef } from "./projects";

const states = {
  open: "Open",
  doing: "In progress",
  blocked: "Blocked",
  done: "Done",
};
const events = { create: "Created", edit: "Revised", link: "Capture linked" };
const t = {
  title: "Tasks",
  interrupt: "Review switch",
  elsewhere: "Open this task’s project scope to review switching.",
  close: "Close",
  create: "Create tasks",
  link: "Link task",
  add: "Add another task",
  remove: "Remove draft",
  edit: "Edit task",
  field: "Task title",
  project: "Project",
  chooseProject: "Choose project",
  clearProject: "Unassign",
  labelOnly: "Text label only",
  projectLink: "Linked project",
  projectChanged: "Project changed. Go back and choose the project again.",
  status: "Status",
  due: "Due date",
  unknown: "No due date",
  commitment: "Commitment",
  overdue: "Overdue",
  review: "Review changes",
  approve: "Approve changes",
  back: "Back",
  sources: "Linked captures",
  history: "Change history",
  source: "Source capture",
  select: "Existing task",
  choose: "Choose a task",
  all: "All tasks",
  empty: "Create tasks from a capture in the inbox.",
  filter: "Show tasks",
  loading: "Loading tasks…",
  failed: "Tasks unavailable. Reload to retry.",
  missing: "Capture unavailable. Reload to check the inbox.",
  conflict:
    "This task changed or was linked elsewhere. Copy unsaved edits and reload.",
  error:
    "Save unconfirmed. Retry approval without editing or reload to check history.",
  invalid: "Check the title, project and date.",
  saved: "Saved locally.",
  local:
    "Only local task records will change. Your captures, priorities and current session stay unchanged.",
  createReview: "New tasks",
  linkReview: "Link this capture to",
  editReview: "Update task",
  original: "Before",
  after: "After",
  cancel: "Cancel",
  linked: "Linked tasks",
  none: "No matching tasks.",
  loadError: "Reload tasks",
  task: "Task",
};
type Fields = ProjectRef & {
  title: string;
  due: string | null;
  commitment: boolean;
  status: keyof typeof states;
};
export type Row = Fields & {
  task: string;
  seq: number;
  capture: string | null;
  recorded: string;
  action: keyof typeof events;
};
type Capture = { id: string; text: string; origin: string; created_at: string };
type View = {
  mode: "create" | "link" | "list";
  capture?: Capture;
  project?: string;
  focus?: string;
};
const empty: Fields = {
  title: "",
  project: "",
  due: null,
  commitment: false,
  status: "open",
};
const path = "/api/tasks";
const headers = { "X-Forest": "1" };
function group(rows: Row[]) {
  const groups = new Map<string, Row[]>();
  for (const row of rows) {
    if (!groups.has(row.task)) groups.set(row.task, []);
    groups.get(row.task)!.push(row);
  }
  const byCapture = new Map<string, Row[]>();
  for (const events of groups.values()) {
    for (const { capture } of events) {
      if (!capture) continue;
      if (!byCapture.has(capture)) byCapture.set(capture, []);
      byCapture.get(capture)!.push(events[0]);
    }
  }
  return { groups: [...groups.values()], byCapture };
}

export function useTasks(
  captures: Capture[],
  format: Intl.DateTimeFormat,
  locale: string,
  interrupt: (task: string) => void,
) {
  const [rows, setRows] = useState<Row[]>();
  const [view, open] = useState<View>();
  const [failed, fail] = useState(false);
  async function load() {
    fail(false);
    try {
      const r = await fetch(path, { headers });
      if (!r.ok) throw Error();
      setRows(await r.json());
    } catch {
      fail(true);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  const { groups, byCapture } = useMemo(() => group(rows ?? []), [rows]);
  const projects = useProjects(rows && groups.map((g) => g[0]), format);
  const liveGroups = groups.map(([r, ...past]) => {
    const p = r.project_id && projects.latest.get(r.project_id);
    return [p ? { ...r, ...reference(p) } : r, ...past];
  });
  function controls(
    capture: Capture,
    classification?: { outcome: string; fields: { project: string } },
  ) {
    if (!rows) return null;
    const linked = byCapture.get(capture.id) ?? [];
    const project =
      classification?.outcome === "confirmed"
        ? classification.fields.project
        : "";
    return (
      <section className="task-links">
        <button onClick={() => open({ mode: "create", capture, project })}>
          {t.create}
        </button>
        {linked.length < groups.length && (
          <button onClick={() => open({ mode: "link", capture })}>
            {t.link}
          </button>
        )}
        {linked.length > 0 && (
          <section>
            {t.linked} ·{" "}
            {linked.map((r) => (
              <button
                key={r.task}
                onClick={() => open({ mode: "list", focus: r.task })}
              >
                <bdi>{r.title}</bdi>
              </button>
            ))}
          </section>
        )}
      </section>
    );
  }
  return {
    controls,
    scope: <ProjectScope projects={projects} />,
    current: liveGroups
      .map((g) => g[0])
      .filter((r) => r.status !== "done" && (r.project_id ?? "") === projectId),
    launcher: (
      <>
        <button onClick={() => open({ mode: "list" })}>{t.title}</button>
        {projects.launcher}
      </>
    ),
    dialog: (
      <>
        {view && (
          <TaskDialog
            interrupt={interrupt}
            groups={liveGroups}
            history={rows ?? []}
            pick={projects.open}
            {...{ captures, format, locale, view }}
            close={() => open(undefined)}
            saved={setRows}
            loading={!rows}
            failed={failed}
            retry={load}
          />
        )}
        {projects.dialog}
      </>
    ),
  };
}

type Props = {
  history: Row[];
  pick: ReturnType<typeof useProjects>["open"];
  interrupt: (task: string) => void;
  groups: Row[][];
  captures: Capture[];
  format: Intl.DateTimeFormat;
  locale: string;
  view: View;
  close: () => void;
  saved: (rows: Row[]) => void;
  loading: boolean;
  failed: boolean;
  retry: () => void;
};
function TaskDialog({
  history,
  pick,
  interrupt,
  groups,
  captures,
  format,
  locale,
  view,
  close,
  saved,
  loading,
  failed,
  retry,
}: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [mode, setMode] = useState<View["mode"] | "edit">(view.mode);
  const [focus, setFocus] = useState(view.focus);
  const [drafts, setDrafts] = useState<Fields[]>([
    { ...empty, project: view.project ?? "" },
  ]);
  const [selected, select] = useState("");
  const [filter, filterBy] = useState("all");
  const [approval, review] = useState("");
  const [busy, working] = useState(false);
  const [message, notify] = useState("");
  useEffect(() => {
    dialog.current?.showModal();
  }, []);
  const snapshots = new Map(history.map((r) => [r.seq, r]));
  const sources = new Map(captures.map((c) => [c.id, c]));
  const current = groups.find(([r]) => r.task === selected)?.[0];
  const capture = view.capture;
  const date = new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeZone: "UTC",
  });
  const now = new Date();
  const today = new Date(
    Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()),
  )
    .toISOString()
    .slice(0, 10);
  const overdue = (f: Fields) =>
    f.status !== "done" && !!f.due && f.due < today;
  const shown = groups.filter(([r]) =>
    focus
      ? r.task === focus
      : filter === "all" ||
        (filter === "commitment"
          ? r.commitment
          : filter === "overdue"
            ? overdue(r)
            : r.status === filter),
  );
  function summary(f: Fields, historical = false) {
    return (
      <section className="task-summary">
        <strong dir="auto">{f.title}</strong>
        <section>
          <span>{states[f.status]}</span>
          {f.commitment && <mark>{t.commitment}</mark>}{" "}
          {f.project && <bdi>{f.project}</bdi>}
          {f.project_id ? (
            <small>
              {t.projectLink} · <bdi>{f.project_id.slice(0, 8)}</bdi>
            </small>
          ) : (
            f.project && <small>{t.labelOnly}</small>
          )}
          <bdi>{f.due ? date.format(new Date(f.due)) : t.unknown}</bdi>
          {!historical && overdue(f) && <em>{t.overdue}</em>}
        </section>
      </section>
    );
  }
  function evidence(c?: Capture) {
    return c ? (
      <section className="task-source">
        <time>{format.format(new Date(c.created_at))}</time>
        <code dir="auto">
          {c.origin} · {c.id}
        </code>
        <blockquote dir="auto">{c.text}</blockquote>
      </section>
    ) : (
      <p>{t.missing}</p>
    );
  }
  function update(i: number, changes: Partial<Fields>) {
    setDrafts(drafts.map((d, j) => (i === j ? { ...d, ...changes } : d)));
  }
  function move(next: typeof mode) {
    setMode(next);
    review("");
    notify("");
    dialog.current?.scrollTo(0, 0);
  }
  async function submit() {
    const data =
      mode === "create"
        ? { capture: capture!.id, tasks: drafts }
        : {
            task: selected,
            previous: current!.seq,
            ...(mode === "edit"
              ? { fields: drafts[0] }
              : { capture: capture!.id }),
          };
    working(true);
    notify("");
    try {
      const response = await fetch(path, {
        method: "POST",
        headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({
          id: approval,
          action: mode,
          approved: true,
          ...data,
        }),
        signal: AbortSignal.timeout(10000),
      });
      if (!response.ok) {
        if (
          response.status === 409 &&
          (await response.json()).detail === "stale_project"
        ) {
          notify(t.projectChanged);
          return;
        }
        notify(
          [404, 409].includes(response.status)
            ? t.conflict
            : response.status === 422
              ? t.invalid
              : t.error,
        );
        return;
      }
      saved(await response.json());
      setFocus(mode === "create" ? undefined : selected);
      filterBy("all");
      move("list");
      notify(t.saved);
    } catch {
      notify(t.error);
    } finally {
      working(false);
    }
  }
  return (
    <dialog
      className="task-dialog"
      ref={dialog}
      onClose={close}
      onCancel={(e) => {
        if (busy) e.preventDefault();
      }}
      aria-label={t.title}
    >
      <section className="task-head">
        <h2>
          {mode === "list"
            ? t.title
            : mode === "create"
              ? t.create
              : mode === "link"
                ? t.link
                : t.edit}
        </h2>
        <button disabled={busy} onClick={close}>
          {t.close}
        </button>
      </section>
      <fieldset className="core" disabled={busy}>
        {message && <p role="status">{message}</p>}
        {failed ? (
          <p>
            {t.failed} <button onClick={retry}>{t.loadError}</button>
          </p>
        ) : loading ? (
          t.loading
        ) : mode === "list" ? (
          <>
            {!groups.length ? (
              <p>{t.empty}</p>
            ) : focus ? (
              <button onClick={() => setFocus(undefined)}>{t.all}</button>
            ) : (
              <label>
                {t.filter}
                <select
                  aria-label={t.filter}
                  value={filter}
                  onChange={(e) => filterBy(e.target.value)}
                >
                  {Object.entries({
                    all: t.all,
                    ...states,
                    commitment: t.commitment,
                    overdue: t.overdue,
                  }).map(([v, label]) => (
                    <option key={v} value={v}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {!!groups.length && !shown.length && <p>{t.none}</p>}
            {shown.map((g) => {
              const r = g[0],
                links = g.filter((e) => e.capture);
              return (
                <article key={r.task}>
                  {summary(r)}
                  <code>{r.task}</code>
                  <details>
                    <summary>
                      {t.sources} ({links.length})
                    </summary>
                    {links.map((e) => (
                      <section key={e.seq}>
                        {evidence(sources.get(e.capture!))}
                      </section>
                    ))}
                  </details>
                  <details>
                    <summary>
                      {t.history} ({g.length})
                    </summary>
                    {g.map((e) => (
                      <section key={e.seq}>
                        <time>
                          {events[e.action]} ·{" "}
                          {format.format(new Date(e.recorded))}
                        </time>
                        {summary(snapshots.get(e.seq)!, true)}
                        {e.capture && <code>{e.capture}</code>}
                      </section>
                    ))}
                  </details>
                  <button
                    className="link"
                    onClick={() => {
                      const {
                        title,
                        project,
                        project_id,
                        project_revision,
                        status,
                        due,
                        commitment,
                      } = r;
                      setDrafts([
                        {
                          title,
                          project,
                          project_id,
                          project_revision,
                          status,
                          due,
                          commitment,
                        },
                      ]);
                      select(r.task);
                      move("edit");
                    }}
                  >
                    {t.edit}
                  </button>
                  {r.status !== "done" &&
                    (r.project_id ?? "") !== projectId && (
                      <small>{t.elsewhere}</small>
                    )}
                  {r.status !== "done" &&
                    (r.project_id ?? "") === projectId && (
                      <button
                        className="link"
                        onClick={() => {
                          close();
                          interrupt(r.task);
                        }}
                      >
                        {t.interrupt}
                      </button>
                    )}
                </article>
              );
            })}
          </>
        ) : (
          <>
            {mode !== "edit" && (
              <>
                <h3>{t.source}</h3>
                {evidence(capture)}
              </>
            )}
            {approval ? (
              <section className="proposal">
                <h3>
                  {mode === "create"
                    ? t.createReview + " (" + drafts.length + ")"
                    : mode === "edit"
                      ? t.editReview
                      : t.linkReview}
                </h3>
                {current && (
                  <>
                    {mode === "edit" && <small>{t.original}</small>}
                    {summary(current)}
                    <code>{current.task}</code>
                  </>
                )}
                {mode === "edit" && <small>{t.after}</small>}
                {mode !== "link" &&
                  drafts.map((d, i) => <section key={i}>{summary(d)}</section>)}
                <p>{t.local}</p>
                <section className="actions">
                  <button className="save" onClick={submit}>
                    {t.approve}
                  </button>
                  <button onClick={() => move(mode)}>{t.back}</button>
                </section>
              </section>
            ) : (
              <>
                {mode === "link" ? (
                  <label>
                    {t.select}
                    <select
                      aria-label={t.select}
                      value={selected}
                      onChange={(e) => select(e.target.value)}
                    >
                      <option value="">{t.choose}</option>
                      {groups
                        .filter(
                          (g) => !g.some((e) => e.capture === capture?.id),
                        )
                        .map(([r]) => (
                          <option key={r.task} value={r.task}>
                            {r.title} · {r.project} · {r.task.slice(0, 8)}
                          </option>
                        ))}
                    </select>
                  </label>
                ) : (
                  drafts.map((d, i) => (
                    <TaskDraft
                      key={i}
                      i={i}
                      d={d}
                      pick={pick}
                      update={(patch) => update(i, patch)}
                      remove={
                        drafts.length > 1
                          ? () => setDrafts(drafts.filter((_, j) => i !== j))
                          : undefined
                      }
                    />
                  ))
                )}
                {mode === "create" && drafts.length < 50 && (
                  <button
                    onClick={() =>
                      setDrafts([
                        ...drafts,
                        {
                          ...empty,
                          project: drafts.at(-1)!.project,
                          project_id: drafts.at(-1)!.project_id,
                          project_revision: drafts.at(-1)!.project_revision,
                        },
                      ])
                    }
                  >
                    {t.add}
                  </button>
                )}
                <section className="actions">
                  <button
                    className="save"
                    disabled={
                      mode === "link"
                        ? !current
                        : drafts.some((d) => !d.title.trim())
                    }
                    onClick={() => {
                      const invalid =
                        dialog.current?.querySelector<HTMLInputElement>(
                          "input:invalid",
                        );
                      if (invalid) {
                        invalid.reportValidity();
                        return;
                      }
                      review(crypto.randomUUID());
                      dialog.current?.scrollTo(0, 0);
                    }}
                  >
                    {t.review}
                  </button>
                  <button
                    onClick={() => (mode === "edit" ? move("list") : close())}
                  >
                    {t.cancel}
                  </button>
                </section>
              </>
            )}
          </>
        )}
      </fieldset>
    </dialog>
  );
}

function TaskDraft({
  pick,
  i,
  d,
  update,
  remove,
}: {
  pick: Props["pick"];
  i: number;
  d: Fields;
  update: (patch: Partial<Fields>) => void;
  remove?: () => void;
}) {
  return (
    <section className="task-draft">
      <strong>
        {t.task} {i + 1}
      </strong>
      <label>
        {t.field}
        <input
          dir="auto"
          maxLength={300}
          value={d.title}
          onChange={(e) => update({ title: e.target.value })}
        />
      </label>
      <label>
        {t.project}
        <input
          dir="auto"
          maxLength={120}
          readOnly={!!d.project_id}
          value={d.project}
          onChange={(e) => update({ project: e.target.value })}
        />
      </label>
      <div className="project-actions">
        <button
          onClick={() =>
            pick({ label: d.project, selected: d.project_id, pick: update })
          }
        >
          {t.chooseProject}
        </button>
        {d.project_id ? (
          <>
            <small>
              {t.projectLink} · <bdi>{d.project_id.slice(0, 8)}</bdi>
            </small>
            <button
              onClick={() =>
                update({
                  project: "",
                  project_id: null,
                  project_revision: null,
                })
              }
            >
              {t.clearProject}
            </button>
          </>
        ) : (
          d.project && <small>{t.labelOnly}</small>
        )}
      </div>
      <section className="selectors">
        <label>
          {t.status}
          <select
            aria-label={t.status}
            value={d.status}
            onChange={(e) =>
              update({
                status: e.target.value as Fields["status"],
              })
            }
          >
            {Object.entries(states).map(([v, label]) => (
              <option key={v} value={v}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.due}
          <input
            type="date"
            dir="ltr"
            min="0001-01-01"
            max="9999-12-31"
            value={d.due ?? ""}
            onChange={(e) => update({ due: e.target.value || null })}
          />
        </label>
      </section>
      <label className="task-check">
        <input
          type="checkbox"
          checked={d.commitment}
          onChange={(e) => update({ commitment: e.target.checked })}
        />
        {t.commitment}
      </label>
      {remove && <button onClick={remove}>{t.remove}</button>}
    </section>
  );
}
