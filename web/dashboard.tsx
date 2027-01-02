import { HandoffReturns } from "./handoff-returns";
import { HandoffPreview } from "./handoff-preview";
import { useEffect, useRef, useState } from "react";
import { enter, projectId, scopeHeaders } from "./scope";
import "./dashboard.css";

const t = {
  title: "Dashboard",
  close: "Close",
  focus: "In focus",
  idle: "No focused session",
  unassigned: "Unassigned",
  portfolio: "Portfolio",
  find: "Find projects",
  empty: "Create a project with Change scope to see it here.",
  noMatch: "No matching projects.",
  loading: "Loading dashboard…",
  failed: "Dashboard unavailable. Reload to try again.",
  reload: "Reload",
  checked: "Checked",
  revision: "Execution revision",
  view: "View project",
  workspace: "Open project workspace",
  back: "Back to portfolio",
  all: "All work",
  noWork: "No tasks in this view.",
  next: "Next action",
  blocker: "Blocker",
  unknown: "Unknown",
  due: "Due",
  overdue: "Overdue",
  owner: "Owner",
  worker: "Assigned worker",
  nextDue: "Nearest open deadline",
  lastVerified: "Latest current verification",
  lastAccepted: "Latest acceptance decision",
  earlier: "Earlier acceptance needs review",
  waiting: "Waiting for",
  dependencies: "Dependencies",
  unavailableTask: "Task unavailable",
  taskRevision: "Task revision",
  checks: "Acceptance checks",
  reported: "Reported progress",
  evidence: "View evidence",
  captured: "Capture",
  person: "Person",
  team: "Team",
  ai: "AI",
};
const groupLabels = {
  pending: "Pending",
  review: "Needs review",
  blocked: "Blocked",
  accepted: "Accepted",
  unavailable: "Unavailable",
};
const labels: Record<string, string> = {
  open: "Open",
  done: "Done",
  doing: "In progress",
  blocked: "Blocked",
  assign: "Assigned",
  report: "Report recorded",
  verify: "Verified",
  accept: "Acceptance recorded",
  return: "Changes requested",
  reported: "Reported",
  merged: "Merged",
  pass: "Passed",
  fail: "Failed",
  unknown: "Unknown",
  current: "Current",
  changed: "Evidence changed",
  unavailable: "Evidence unavailable",
  missing: "Missing evidence",
  no_report: "Awaiting report",
  task_changed: "Task changed",
  dependency_changed: "Dependency changed",
};
type Group = keyof typeof groupLabels;
type Ref = {
  rev: number;
  date: string;
  text: string;
  detail: string;
  origin?: string;
  capture?: string;
};
type Decision = { revision: number; date: string };
type Work = {
  id: string;
  group: Group;
  title?: string;
  due?: string | null;
  revision?: number;
  owner?: string;
  worker?: string;
  next_step?: string;
  blocker?: string;
  verified?: Decision | null;
  acceptance?: (Decision & { current: boolean }) | null;
};
type Task = Work & {
  role?: "person" | "team" | "ai";
  task_revision?: number;
  task_status?: string;
  task_date?: string;
  recorded?: string;
  stage?: string;
  progress?: string;
  reported_at?: string;
  gaps?: string[];
  dependencies?: { id: string; title: string | null; waiting: boolean }[];
  checks?: {
    criterion: string;
    check: {
      result: string;
      freshness: string;
      reference?: Ref | null;
      evidence: string | null;
    } | null;
  }[];
};
type Project = {
  id: string;
  name: string;
  revision: number;
  as_of: string | null;
  counts: Record<Group, number>;
  next: Work | null;
  deadline: Work | null;
  verified: Work | null;
  acceptance: Work | null;
  tasks?: Task[];
};
type Portfolio = {
  projects: Project[];
  focus: {
    project: string | null;
    activity: string;
    revision: number;
    date: string;
  } | null;
  checked_at: string;
};
const path = "/api/dashboard";

export function Dashboard({ format }: { format: Intl.DateTimeFormat }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    if (open) ref.current?.showModal();
  }, [open]);
  return (
    <>
      <button onClick={() => setOpen(true)}>{t.title}</button>
      {open && (
        <dialog
          className="linked project-dashboard"
          aria-label={t.title}
          ref={ref}
          onClose={() => setOpen(false)}
        >
          <div className="lk-head">
            <h2>{t.title}</h2>
            <button onClick={() => ref.current?.close()}>{t.close}</button>
          </div>
          <Workspace format={format} close={() => ref.current?.close()} />
        </dialog>
      )}
    </>
  );
}

function Workspace({
  format,
  close,
}: {
  format: Intl.DateTimeFormat;
  close: () => void;
}) {
  const [data, setData] = useState<Portfolio>();
  const [error, setError] = useState(false);
  const [selected, select] = useState("");
  const [filter, setFilter] = useState<Group | "all">("all");
  const [item, openTask] = useState("");
  const [search, query] = useState("");
  const [refresh, reload] = useState(0);
  const head = useRef<HTMLHeadingElement>(null);
  const locale = format.resolvedOptions().locale;
  const number = new Intl.NumberFormat(locale);
  const day = new Intl.DateTimeFormat(locale, { dateStyle: "medium" });
  const date = (v?: string | null) =>
    v ? format.format(new Date(v)) : t.unknown;
  const rev = (n?: number) =>
    n === undefined ? t.unknown : "#" + number.format(n);
  const norm = (value: string) => value.normalize("NFC").toLocaleLowerCase();
  useEffect(() => {
    let request: AbortController | undefined;
    async function load() {
      if (request) return;
      const controller = new AbortController();
      request = controller;
      try {
        const url = selected
          ? path + "?selected=" + encodeURIComponent(selected)
          : path;
        const response = await fetch(url, {
          headers: scopeHeaders,
          signal: AbortSignal.any([
            controller.signal,
            AbortSignal.timeout(10000),
          ]),
        });
        if (!response.ok) throw Error(String(response.status));
        const result: Portfolio = await response.json();
        if (!controller.signal.aborted) {
          setData(result);
          setError(false);
        }
      } catch {
        if (!controller.signal.aborted) {
          setData(undefined);
          setError(true);
        }
      } finally {
        request = undefined;
      }
    }
    function visible() {
      if (!document.hidden) void load();
    }
    void load();
    const timer = window.setInterval(visible, 12000);
    window.addEventListener("focus", visible);
    document.addEventListener("visibilitychange", visible);
    return () => {
      request?.abort();
      window.clearInterval(timer);
      window.removeEventListener("focus", visible);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [selected, refresh]);
  const project = data?.projects.find((p) => p.id === selected && p.tasks);
  useEffect(() => {
    if (project) head.current?.focus();
  }, [project?.id]);

  function pick(id: string, group: Group | "all" = "all", task = "") {
    select(id);
    setFilter(group);
    openTask(task);
  }
  function workspace(id: string) {
    if (id === projectId) close();
    else enter(id);
  }
  function counters(p: Project) {
    return (
      <div className="dash-counts">
        {Object.entries(groupLabels).map(([key, label]) => (
          <button
            key={key}
            aria-pressed={p.id === selected && filter === key}
            onClick={() => pick(p.id, key as Group)}
          >
            <strong>{number.format(p.counts[key as Group])}</strong> {label}
          </button>
        ))}
      </div>
    );
  }
  function deadline(due: string) {
    const value = new Date(due + "T00:00:00");
    const now = new Date();
    now.setHours(0, 0, 0, 0);
    return (
      <span>
        {t.due} · {day.format(value)}
        {value < now ? " · " + t.overdue : ""}
      </span>
    );
  }
  function overview(p: Project) {
    const next = p.next;
    const due = p.deadline;
    const verified = p.verified;
    const accepted = p.acceptance;
    return (
      <div className="dash-summary">
        <div>
          <span>{next?.blocker ? t.blocker : t.next}</span>
          {next ? (
            <button
              className="dash-text"
              onClick={() => pick(p.id, "all", next.id)}
              dir="auto"
            >
              {next.blocker || next.next_step || next.title}
            </button>
          ) : (
            <p>{t.unknown}</p>
          )}
          {next?.worker && (
            <small>
              <bdi>{next.worker}</bdi>
            </small>
          )}
        </div>
        {due?.due && (
          <div>
            <span>{t.nextDue}</span>
            <button
              className="dash-text"
              onClick={() => pick(p.id, "all", due.id)}
            >
              <bdi>{due.title}</bdi> · {deadline(due.due)}
            </button>
          </div>
        )}
        <div>
          <span>{t.lastVerified}</span>
          {verified?.verified ? (
            <button
              className="dash-text"
              onClick={() => pick(p.id, "all", verified.id)}
            >
              <bdi>{verified.title}</bdi> · {date(verified.verified.date)}
            </button>
          ) : (
            <p>{t.unknown}</p>
          )}
        </div>
        {accepted?.acceptance && (
          <div>
            <span>{t.lastAccepted}</span>
            <button
              className="dash-text"
              onClick={() => pick(p.id, "all", accepted.id)}
            >
              <bdi>{accepted.title}</bdi> · {date(accepted.acceptance.date)}
            </button>
            {!accepted.acceptance.current && <small>{t.earlier}</small>}
          </div>
        )}
      </div>
    );
  }
  function drill(task: Task, p: Project) {
    if (!task.title)
      return (
        <div>
          <p>{t.unavailableTask}</p>
          <code dir="ltr">{task.id}</code>
        </div>
      );
    return (
      <div>
        <p>
          {t.taskRevision} · {rev(task.task_revision)} · {date(task.task_date)}
        </p>
        {task.worker && (
          <HandoffPreview
            key={p.id + task.id + task.revision + task.task_revision}
            project={p.id}
            task={task.id}
            format={format}
          />
        )}
        {task.worker && (
          <HandoffReturns
            key={p.id + task.id}
            path={`/api/dashboard/${encodeURIComponent(p.id)}/tasks/${encodeURIComponent(task.id)}/handoff/returns`}
            format={format}
            onApplied={() => reload((revision) => revision + 1)}
          />
        )}
        {task.worker && (
          <p>
            {t.worker} · <bdi>{task.worker}</bdi> · {task.role && t[task.role]}
            <br />
            {t.owner} · <bdi>{task.owner}</bdi>
          </p>
        )}
        <p>
          {task.blocker ? t.blocker : t.next} ·{" "}
          <bdi>{task.blocker || task.next_step || t.unknown}</bdi>
        </p>
        {task.recorded && (
          <p>
            {t.revision} · {rev(task.revision)} · {date(task.recorded)}
          </p>
        )}
        {task.progress && (
          <p>
            {t.reported} · {labels[task.progress]} · {date(task.reported_at)}
          </p>
        )}
        {task.verified && (
          <p>
            {labels.verify} · {rev(task.verified.revision)} ·{" "}
            {date(task.verified.date)}
          </p>
        )}
        {task.acceptance && (
          <p>
            {task.acceptance.current ? labels.accept : t.earlier} ·{" "}
            {rev(task.acceptance.revision)} · {date(task.acceptance.date)}
          </p>
        )}
        {task.dependencies?.length ? (
          <div className="dash-evidence">
            <strong>{t.dependencies}</strong>
            {task.dependencies.map((dep) => (
              <p key={dep.id}>
                {dep.waiting && <>{t.waiting} · </>}
                {dep.title ? (
                  <button
                    className="dash-text"
                    onClick={() => pick(p.id, "all", dep.id)}
                    dir="auto"
                  >
                    {dep.title}
                  </button>
                ) : (
                  t.unavailableTask
                )}
              </p>
            ))}
          </div>
        ) : null}
        {task.gaps?.length ? (
          <p className="exec-warn">
            {task.gaps.map((g) => labels[g] ?? g).join(" · ")}
          </p>
        ) : null}
        {!!task.checks?.length && (
          <div className="dash-evidence">
            <strong>{t.checks}</strong>
            {task.checks.map(({ criterion, check }, i) => (
              <div className="dash-proof" key={i}>
                <div className="exec-line">
                  <strong dir="auto">{criterion}</strong>
                  <span>
                    {check
                      ? labels[check.result] + " · " + labels[check.freshness]
                      : t.unknown}
                  </span>
                </div>
                {check?.reference && (
                  <details>
                    <summary>
                      {t.evidence} · <bdi>{check.reference.text}</bdi>
                    </summary>
                    <p>
                      {rev(check.reference.rev)} · {date(check.reference.date)}
                    </p>
                    <p dir="auto">{check.reference.detail}</p>
                    {check.reference.origin && (
                      <p dir="auto">{check.reference.origin}</p>
                    )}
                    {check.reference.capture && (
                      <p>
                        {t.captured} · <bdi>{check.reference.capture}</bdi>
                      </p>
                    )}
                    <code dir="ltr">{check.evidence}</code>
                  </details>
                )}
              </div>
            ))}
          </div>
        )}
        <code dir="ltr">{task.id}</code>
      </div>
    );
  }
  const projects = data?.projects.filter((p) =>
    norm(p.name).includes(norm(search.trim())),
  );
  const focus = data?.focus;
  const focusName = focus?.project
    ? data?.projects.find((p) => p.id === focus.project)?.name
    : t.unassigned;
  const rows =
    project?.tasks?.filter((r) => filter === "all" || r.group === filter) ?? [];
  return (
    <div className="core">
      <div className="dash-focus exec-line">
        <div>
          <strong>{t.focus}</strong>
          {focus ? (
            <p>
              <bdi>{focusName}</bdi> · <bdi>{focus.activity}</bdi> ·{" "}
              {date(focus.date)}
            </p>
          ) : (
            <p>{data ? t.idle : t.unknown}</p>
          )}
        </div>
        <div>
          <button onClick={() => reload((v) => v + 1)}>{t.reload}</button>
          {data && (
            <small>
              {t.checked} · {date(data.checked_at)}
            </small>
          )}
        </div>
      </div>
      {error ? (
        <p role="status">{t.failed}</p>
      ) : !data ? (
        <p role="status">{t.loading}</p>
      ) : selected ? (
        !project ? (
          <p role="status">{t.loading}</p>
        ) : (
          <section className="dash-project">
            <div className="exec-line">
              <button onClick={() => pick("")}>{t.back}</button>
              <button onClick={() => workspace(project.id)}>
                {t.workspace}
              </button>
            </div>
            <h3 ref={head} tabIndex={-1} dir="auto">
              {project.name}
            </h3>
            <p>
              {t.revision} · {rev(project.revision)} · {date(project.as_of)}
            </p>
            {overview(project)}
            <div className="dash-filters">
              <button
                aria-pressed={filter === "all"}
                onClick={() => pick(project.id)}
              >
                {t.all}
              </button>
              {counters(project)}
            </div>
            {!rows.length && <p>{t.noWork}</p>}
            {rows.map((task) => (
              <section className="dash-task" key={task.id}>
                <button
                  className="dash-task-title"
                  aria-expanded={item === task.id}
                  onClick={() => openTask(item === task.id ? "" : task.id)}
                >
                  <bdi>{task.title ?? t.unavailableTask}</bdi>
                  <span>{groupLabels[task.group]}</span>
                </button>
                <div className="dash-meta">
                  {task.task_status && <span>{labels[task.task_status]}</span>}
                  {task.stage && <span>{labels[task.stage]}</span>}
                  {task.due && deadline(task.due)}
                </div>
                {item === task.id && drill(task, project)}
              </section>
            ))}
          </section>
        )
      ) : (
        <section>
          <div className="dash-intro">
            <h3>{t.portfolio}</h3>
            <input
              type="search"
              dir="auto"
              aria-label={t.find}
              placeholder={t.find}
              value={search}
              onChange={(e) => query(e.target.value)}
            />
          </div>
          {!projects?.length && (
            <p>{data.projects.length ? t.noMatch : t.empty}</p>
          )}
          <div className="dash-grid">
            {projects?.map((p) => (
              <section className="dash-card" key={p.id}>
                <div className="exec-line">
                  <h4 dir="auto">{p.name}</h4>
                  <button onClick={() => pick(p.id)}>{t.view}</button>
                </div>
                <p className="dash-meta">
                  {t.revision} · {rev(p.revision)} · {date(p.as_of)}
                </p>
                {counters(p)}
                {overview(p)}
              </section>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
