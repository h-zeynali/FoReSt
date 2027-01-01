import { useEffect, useRef, useState } from "react";
import "./projects.css";

const t = {
  title: "Projects",
  choose: "Choose project",
  search: "Search projects",
  new: "New project",
  name: "Project name",
  create: "Create project",
  rename: "Rename project",
  save: "Save new name",
  close: "Close",
  back: "Back to projects",
  cancel: "Cancel",
  id: "Project ID",
  history: "Name history",
  tasks: "Linked tasks",
  none: "No tasks linked yet.",
  empty: "Create your first project to group related work.",
  noMatch: "No matching projects.",
  hint: "Creates a local project immediately. Closing a task draft will not remove it.",
  change:
    "This changes the name for all linked tasks. The ID, earlier names and session history stay intact.",
  duplicate:
    "A project already uses this name. Choose a different name or return to the list.",
  stale:
    "The project changed. Close and reopen Projects to review the latest name.",
  invalid: "Enter a visible, single-line project name.",
  failed: "Could not load projects. Close and reopen to retry.",
  retry: "Save unconfirmed. Retry unchanged or reopen Projects to check.",
  loading: "Loading projects…",
  linked: "Linked",
  select: "Select",
  open: "View",
  unknown: "Task list unavailable.",
  current: "Current name",
};
const url = "/api/projects";
const headers = { "X-Forest": "1" };
type Project = {
  project_id: string;
  seq: number;
  name: string;
  recorded: string;
};
export type ProjectRef = {
  project: string;
  project_id?: string | null;
  project_revision?: number | null;
};
type PickRequest = {
  label: string;
  selected?: string | null;
  pick: (ref: ProjectRef) => void;
};
export function reference(p: Project) {
  return { project: p.name, project_id: p.project_id, project_revision: p.seq };
}
type Work = { title: string; task: string; project_id?: string | null };

function currentProjects(rows: Project[]) {
  return new Map(
    rows
      .slice()
      .reverse()
      .map((p) => [p.project_id, p]),
  );
}
function searchKey(name: string) {
  return name.normalize().trim().replace(/\s+/gu, " ").toLowerCase();
}

export function useProjects(
  work: Work[] | undefined,
  format: Intl.DateTimeFormat,
) {
  const [rows, setRows] = useState<Project[]>([]);
  const [view, open] = useState<PickRequest | null>();
  const latest = currentProjects(rows);
  useEffect(() => {
    let live = true;
    read()
      .then((data) => {
        if (live)
          setRows((previous) =>
            previous.length > data.length ? previous : data,
          );
      })
      .catch(() => {
        /* Opening the picker retries and reports failures. */
      });
    return () => {
      live = false;
    };
  }, []);
  return {
    latest,
    open,
    launcher: <button onClick={() => open(null)}>{t.title}</button>,
    dialog: view !== undefined && (
      <ProjectDialog
        {...{ work, format, view }}
        update={setRows}
        close={() => open(undefined)}
      />
    ),
  };
}

async function read(): Promise<Project[]> {
  const r = await fetch(url, { headers, signal: AbortSignal.timeout(10000) });
  if (!r.ok) throw Error();
  return r.json();
}

function ProjectDialog({
  work,
  format,
  view,
  update,
  close,
}: {
  work: Work[] | undefined;
  format: Intl.DateTimeFormat;
  view: PickRequest | null;
  update: (p: Project[]) => void;
  close: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [rows, load] = useState<Project[]>();
  const [filter, search] = useState("");
  const [selected, select] = useState("");
  const [name, edit] = useState<string>();
  const [error, warn] = useState("");
  const [busy, lock] = useState(false);
  const retry = useRef<{ key: string; id: string } | null>(null);
  useEffect(() => {
    ref.current?.showModal();
    let live = true;
    read()
      .then((data) => {
        if (live) {
          load(data);
          update(data);
        }
      })
      .catch(() => {
        if (live) warn(t.failed);
      });
    return () => {
      live = false;
    };
  }, [update]);
  const versions = rows?.filter((p) => p.project_id === selected) ?? [];
  const current = versions[0];
  const linked = work?.filter((w) => w.project_id === selected);
  const query = searchKey(filter);
  const projects = [...currentProjects(rows ?? []).values()]
    .filter((p) => searchKey(p.name).includes(query))
    .sort((a, b) =>
      a.name.localeCompare(b.name, format.resolvedOptions().locale),
    );
  function show(p: Project) {
    if (view) {
      view.pick(reference(p));
      close();
    } else {
      select(p.project_id);
      edit(undefined);
      ref.current?.scrollTo(0, 0);
    }
  }
  async function save() {
    if (!name?.trim()) return;
    lock(true);
    warn("");
    const data = {
      name,
      approved: true,
      project_id: current?.project_id,
      previous: current?.seq ?? 0,
    };
    const key = JSON.stringify(data);
    if (retry.current?.key !== key)
      retry.current = { key, id: crypto.randomUUID() };
    try {
      const r = await fetch(url, {
        method: "POST",
        headers: { ...headers, "Content-Type": "application/json" },
        body: JSON.stringify({ ...data, id: retry.current.id }),
        signal: AbortSignal.timeout(10000),
      });
      const body = await r.json();
      if (!r.ok) {
        warn(
          body.detail === "duplicate_name"
            ? t.duplicate
            : r.status === 409
              ? t.stale
              : r.status === 422
                ? t.invalid
                : t.retry,
        );
        return;
      }
      const events: Project[] = body.events;
      update(events);
      load(events);
      search("");
      retry.current = null;
      const p = events.find((p) => p.project_id === body.project_id)!;
      if (p.name !== name) {
        warn(t.stale);
        return;
      }
      show(p);
    } catch {
      warn(t.retry);
    } finally {
      lock(false);
    }
  }
  return (
    <dialog
      ref={ref}
      className="task-dialog projects"
      aria-label={view ? t.choose : t.title}
      onClose={close}
      onCancel={(e) => {
        if (busy) e.preventDefault();
      }}
    >
      <div className="task-head">
        <h2>{view ? t.choose : t.title}</h2>
        <button disabled={busy} onClick={close}>
          {t.close}
        </button>
      </div>
      <fieldset className="core" disabled={busy}>
        {error && <p role="alert">{error}</p>}
        {!rows ? (
          !error && t.loading
        ) : name !== undefined ? (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void save();
            }}
          >
            <h3>{current ? t.rename : t.new}</h3>
            {current && (
              <p>
                {t.current} · <bdi>{current.name}</bdi>
              </p>
            )}
            <label>
              {t.name}
              <input
                autoFocus
                dir="auto"
                maxLength={120}
                value={name}
                onChange={(e) => {
                  edit(e.target.value);
                  warn("");
                }}
              />
            </label>
            <p>{current ? t.change : t.hint}</p>
            <div className="actions">
              <button
                type="submit"
                className="save"
                disabled={!name.trim() || name === current?.name}
              >
                {current ? t.save : t.create}
              </button>
              <button
                type="button"
                onClick={() => {
                  edit(undefined);
                  warn("");
                }}
              >
                {t.cancel}
              </button>
            </div>
          </form>
        ) : current ? (
          <>
            <button onClick={() => select("")}>{t.back}</button>
            <section className="project-card">
              <h2 dir="auto">{current.name}</h2>
              <small>{t.id}</small>
              <code dir="ltr">{current.project_id}</code>
              <button onClick={() => edit(current.name)}>{t.rename}</button>
            </section>
            <h3>
              {t.tasks}
              {linked && " · " + linked.length}
            </h3>
            {!linked ? (
              <p>{t.unknown}</p>
            ) : !linked.length ? (
              <p>{t.none}</p>
            ) : (
              <ul>
                {linked.map((w) => (
                  <li key={w.task}>
                    <bdi>{w.title}</bdi>
                  </li>
                ))}
              </ul>
            )}
            <details>
              <summary>
                {t.history} ({versions.length})
              </summary>
              {versions.map((p) => (
                <p key={p.seq}>
                  <time>{format.format(new Date(p.recorded))}</time> ·{" "}
                  <bdi>{p.name}</bdi>
                </p>
              ))}
            </details>
          </>
        ) : (
          <>
            <label>
              {t.search}
              <input
                type="search"
                dir="auto"
                value={filter}
                onChange={(e) => search(e.target.value)}
              />
            </label>
            <button
              className="save"
              onClick={() => edit(filter || view?.label || "")}
            >
              + {t.new}
            </button>
            <section className="project-list">
              {!projects.length && <p>{rows.length ? t.noMatch : t.empty}</p>}
              {projects.map((p) => (
                <button key={p.project_id} onClick={() => show(p)}>
                  <bdi>{p.name}</bdi>
                  <small>
                    {view?.selected === p.project_id
                      ? t.linked
                      : view
                        ? t.select
                        : t.open}
                  </small>
                </button>
              ))}
            </section>
          </>
        )}
      </fieldset>
    </dialog>
  );
}
