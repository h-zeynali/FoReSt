import { useEffect, useRef, useState } from "react";
import { local } from "./desk-api";
import { projectId } from "./scope";
import "./execution-state.css";

const t = {
  title: "Execution state",
  close: "Close",
  reload: "Reload",
  choose: "Use Change scope to select a project first.",
  empty: "Assign a task to this project in Tasks to get started.",
  task: "Project task",
  revision: "Project revision",
  history: "Earlier revisions",
  json: "Machine-readable state",
  unavailable: "Task unavailable",
  loading: "Loading project…",
  retry: "Could not load this project. Try again.",
  stale:
    "The project or evidence changed. Reload and review the current revision.",
  invalid:
    "Check the fields. Use unique criteria, avoid circular dependencies and provide evidence for pass or fail.",
  failed:
    "Save unconfirmed. Retry without edits or reload to check the revision.",
  saved: "Revision saved locally.",
  cancel: "Cancel",
  owner: "Accountable owner",
  worker: "Assigned worker",
  role: "Worker type",
  scope: "Scope",
  exclusions: "Exclusions",
  deliverable: "Expected deliverable",
  criteria: "Acceptance criteria",
  lines: "One criterion per line",
  dependencies: "Depends on",
  next_step: "Next step",
  blocker: "Blocker",
  direction: "Enter a next step or an explicit blocker.",
  progress: "Reported progress",
  evidence: "Evidence",
  none: "No evidence",
  result: "Check result",
  reason: "Decision reason",
  hint: "Choose project evidence from Linked knowledge. A report alone cannot verify or accept work.",
  fresh:
    "New assignments and reports start a fresh review. Previous decisions remain in history.",
  accept: "Accepted",
  pending: "Not accepted",
  expired: "Earlier acceptance needs review",
  waiting: "Waiting for acceptance",
  actor: "Local owner",
  assign: "Assign work",
  reassign: "Revise assignment",
  report: "Record report",
  verify: "Verify checks",
  approve: "Accept outcome",
  reject: "Request changes",
  assignSave: "Confirm assignment",
  reportSave: "Confirm report",
  verifySave: "Confirm verification",
  acceptSave: "Confirm acceptance",
  returnSave: "Confirm request",
  reference: "View evidence",
  show: "Review before confirming",
  missingDep:
    "Unavailable dependencies will be removed if you confirm this assignment.",
  needs: "Review needed",
  noPlan: "No assignment yet.",
};
const labels: Record<string, string> = {
  reported: "Reported",
  merged: "Merged",
  person: "Person",
  team: "Team",
  ai: "AI",
  assign: "Assigned",
  report: "Report recorded",
  verify: "Verified",
  accept: "Acceptance recorded",
  return: "Changes requested",
  unknown: "Unknown",
  fail: "Failed",
  pass: "Passed",
  current: "Current",
  changed: "Evidence changed",
  unavailable: "Evidence unavailable",
  missing: "Missing evidence",
  blocked: "Blocked",
  no_report: "Awaiting report",
  dependency_changed: "Dependency changed",
  task_changed: "Task changed. Revise assignment.",
  open: "Open",
  done: "Done",
  doing: "In progress",
};
type Reference = {
  rev: number;
  date: string;
  text: string;
  kind: string;
  detail: string;
  origin?: string;
  capture?: string;
};
type Step = "assign" | "report" | "verify" | "accept" | "return";
type Entry = {
  action: Step;
  revision: number;
  date: string;
  owner: string;
  worker: string;
  role: string;
  scope: string;
  exclusions: string;
  deliverable: string;
  criteria: string[];
  dependencies: string[];
  next_step: string;
  blocker: string;
  progress?: string;
  reason?: string;
  reported_at?: string;
  checks?: {
    result: string;
    evidence: string | null;
    freshness: string;
    reference?: Reference | null;
  }[];
};
type Task = {
  task: Reference;
  current: Entry | null;
  history: Entry[];
  gaps: string[];
  waiting: string[];
  accepted: boolean;
  ready: boolean;
};
type State = {
  name: string;
  project: string;
  revision: number;
  as_of: string | null;
  stamp: string;
  tasks: Record<string, Task | null>;
  evidence: Record<string, Reference>;
};
type DateFormat = { format: Intl.DateTimeFormat };
const url = "/api/execution-state";
const names = {
  assign: t.assignSave,
  report: t.reportSave,
  verify: t.verifySave,
  accept: t.acceptSave,
  return: t.returnSave,
};

function EvidencePicker({
  index,
  evidence,
  date,
  rev,
}: {
  index: number;
  evidence: State["evidence"];
  date: (v: string) => string;
  rev: (n: number) => string;
}) {
  const [key, select] = useState("");
  const ref = evidence[key];
  return (
    <>
      <label>
        {t.evidence}
        <select
          name={"ref" + index}
          value={key}
          onChange={(e) => select(e.target.value)}
        >
          <option value="">{t.none}</option>
          {Object.entries(evidence).map(([k, r]) => (
            <option value={k} key={k}>
              {r.text.slice(0, 100)} · {rev(r.rev)} · {k.slice(2, 10)}
            </option>
          ))}
        </select>
      </label>
      {ref && (
        <blockquote>
          <bdi>{ref.text}</bdi>
          <p dir="auto">{ref.detail}</p>
          <small>
            {date(ref.date)} · {rev(ref.rev)}
          </small>
          {ref.origin && <p dir="auto">{ref.origin}</p>}
        </blockquote>
      )}
    </>
  );
}

export function ExecutionState({ format }: DateFormat) {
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
          className="linked execution"
          ref={ref}
          aria-label={t.title}
          onClose={() => setOpen(false)}
        >
          <div className="lk-head">
            <h2>{t.title}</h2>
            <button onClick={() => ref.current?.close()}>{t.close}</button>
          </div>
          {projectId ? <Workspace format={format} /> : <p>{t.choose}</p>}
        </dialog>
      )}
    </>
  );
}

function Workspace({ format }: DateFormat) {
  const [data, setData] = useState<State>();
  const [selected, select] = useState("");
  const [mode, edit] = useState<Step>();
  const [status, message] = useState("");
  const [busy, lock] = useState(false);
  const retry = useRef<{ key: string; id: string } | null>(null);
  const date = (v: string) => format.format(new Date(v));
  const number = new Intl.NumberFormat(format.resolvedOptions().locale);
  const rev = (n: number) => "#" + number.format(n);
  async function load() {
    lock(true);
    message("");
    edit(undefined);
    try {
      setData(await local(url));
      retry.current = null;
    } catch {
      setData(undefined);
      message(t.retry);
    } finally {
      lock(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);
  if (!data)
    return (
      <p role="status">
        {status || t.loading}{" "}
        {!busy && <button onClick={load}>{t.reload}</button>}
      </p>
    );
  const { tasks, evidence, revision, stamp } = data;
  const keys = Object.keys(tasks);
  const id = Object.hasOwn(tasks, selected)
    ? selected
    : (keys.find((k) => tasks[k]) ?? keys[0]);
  const item = tasks[id];
  const plan = item?.current;
  const title = (k: string) => tasks[k]?.task.text ?? t.unavailable;
  const other = keys.filter((k) => k !== id && tasks[k]);
  function start(step?: Step) {
    message("");
    edit(step);
  }
  async function save(form: FormData) {
    if (!mode || busy) return;
    const value = (key: string) => String(form.get(key) ?? "");
    const direction = {
      next_step: value("next_step"),
      blocker: value("blocker"),
    };
    const fields =
      mode === "assign"
        ? {
            ...direction,
            owner: value("owner"),
            worker: value("worker"),
            role: value("role"),
            scope: value("scope"),
            exclusions: value("exclusions"),
            deliverable: value("deliverable"),
            criteria: value("criteria")
              .split("\n")
              .filter((c) => c.trim()),
            dependencies: form.getAll("dependency"),
          }
        : mode === "report"
          ? {
              ...direction,
              progress: value("progress"),
              checks: plan?.criteria.map((_, i) => ({
                result: value("result" + i),
                evidence: value("ref" + i) || null,
              })),
            }
          : { reason: value("reason") };
    const body = {
      action: mode,
      task: id,
      previous: revision,
      stamp,
      approved: true,
      ...fields,
    };
    const key = JSON.stringify(body);
    if (retry.current?.key !== key)
      retry.current = { key, id: crypto.randomUUID() };
    lock(true);
    message("");
    try {
      setData(await local(url, { ...body, id: retry.current.id }));
      retry.current = null;
      edit(undefined);
      message(t.saved);
    } catch (error) {
      const code = error instanceof Error ? error.message : "";
      if (code === "409" || code === "404") {
        setData(undefined);
        message(t.stale);
      } else message(code === "422" ? t.invalid : t.failed);
    } finally {
      lock(false);
    }
  }

  function details(entry: Entry) {
    return (
      <>
        <div className="exec-line">
          <strong>
            {labels[entry.action]} · {rev(entry.revision)}
          </strong>
          <small>
            {t.actor} · {date(entry.date)}
          </small>
        </div>
        <dl>
          <dt>{t.owner}</dt>
          <dd dir="auto">{entry.owner}</dd>
          <dt>{t.worker}</dt>
          <dd>
            <bdi>{entry.worker}</bdi> · {labels[entry.role]}
          </dd>
          {(
            [
              "scope",
              "exclusions",
              "deliverable",
              "next_step",
              "blocker",
              "reason",
            ] as const
          ).map(
            (k) =>
              entry[k] && (
                <div key={k}>
                  <dt>{t[k]}</dt>
                  <dd dir="auto">{entry[k]}</dd>
                </div>
              ),
          )}
          {entry.dependencies.length > 0 && (
            <>
              <dt>{t.dependencies}</dt>
              {entry.dependencies.map((k) => (
                <dd key={k}>
                  <bdi>{title(k)}</bdi> · <bdi>{k.slice(2, 10)}</bdi>
                </dd>
              ))}
            </>
          )}
          {entry.progress && entry.reported_at && (
            <>
              <dt>{t.progress}</dt>
              <dd>
                {labels[entry.progress]} · {date(entry.reported_at)}
              </dd>
            </>
          )}
        </dl>
        <h4>{t.criteria}</h4>
        {entry.criteria.map((criterion, i) => {
          const check = entry.checks?.[i];
          const ref = check?.reference;
          return (
            <section className="exec-check" key={i}>
              <div className="exec-line">
                <bdi>{criterion}</bdi>
                {check && (
                  <strong>
                    {labels[check.result]} · {labels[check.freshness]}
                  </strong>
                )}
              </div>
              {ref && (
                <details>
                  <summary>
                    {t.reference} · <bdi>{ref.text}</bdi>
                  </summary>
                  <p>
                    {date(ref.date)} · {rev(ref.rev)}
                  </p>
                  <p dir="auto">{ref.detail}</p>
                  {ref.origin && <p dir="auto">{ref.origin}</p>}
                  {ref.capture && <code dir="ltr">{ref.capture}</code>}
                  <code dir="ltr">{check?.evidence}</code>
                </details>
              )}
            </section>
          );
        })}
      </>
    );
  }

  function field(
    key:
      | "owner"
      | "worker"
      | "scope"
      | "exclusions"
      | "deliverable"
      | "next_step"
      | "blocker"
      | "reason",
    optional = false,
  ) {
    return (
      <label>
        {t[key]}
        <textarea
          name={key}
          dir="auto"
          required={!optional}
          maxLength={2000}
          defaultValue={key === "reason" ? "" : plan?.[key]}
        />
      </label>
    );
  }
  function options(values: string[]) {
    return values.map((v) => (
      <option key={v} value={v}>
        {labels[v]}
      </option>
    ));
  }
  return (
    <fieldset className="core" disabled={busy}>
      <div className="exec-line">
        <div>
          <strong>
            <bdi>{data.name}</bdi> · {t.revision} {rev(revision)}
          </strong>
          {data.as_of && <time>{date(data.as_of)}</time>}
        </div>
        <button onClick={load}>{t.reload}</button>
      </div>
      {!keys.length ? (
        <p>{t.empty}</p>
      ) : (
        <>
          <label>
            {t.task}
            <select
              value={id}
              onChange={(e) => {
                select(e.target.value);
                start();
              }}
            >
              {keys.map((k) => (
                <option key={k} value={k}>
                  {title(k)} · {k.slice(2, 10)}
                </option>
              ))}
            </select>
          </label>
          {item ? (
            <>
              <section className="exec-panel" key={id + revision}>
                <div className="exec-line">
                  <h3 dir="auto">{item.task.text}</h3>
                  <span className={item.accepted ? "exec-ok" : "exec-wait"}>
                    {item.accepted
                      ? t.accept
                      : plan?.action === "accept"
                        ? t.expired
                        : t.pending}
                  </span>
                </div>
                <small>
                  {labels[item.task.detail]} · {rev(item.task.rev)} ·{" "}
                  {date(item.task.date)}
                </small>
                {plan ? (
                  <>
                    {details(plan)}
                    {item.gaps.length > 0 && (
                      <p className="exec-warn">
                        {t.needs} ·{" "}
                        {item.gaps.map((g) => labels[g]).join(" · ")}
                      </p>
                    )}
                    {item.waiting.map((k) => (
                      <p className="exec-warn" key={k}>
                        {t.waiting} · <bdi>{title(k)}</bdi>
                      </p>
                    ))}
                  </>
                ) : (
                  <p>{t.noPlan}</p>
                )}
                {!mode && (
                  <div className="actions">
                    <button onClick={() => start("assign")}>
                      {plan ? t.reassign : t.assign}
                    </button>
                    {plan && !item.gaps.includes("task_changed") && (
                      <>
                        <button onClick={() => start("report")}>
                          {t.report}
                        </button>
                        {plan.checks && plan.action !== "return" && (
                          <button onClick={() => start("return")}>
                            {t.reject}
                          </button>
                        )}
                        {item.ready && plan.action === "report" && (
                          <button
                            className="save"
                            onClick={() => start("verify")}
                          >
                            {t.verify}
                          </button>
                        )}
                        {item.ready && plan.action === "verify" && (
                          <button
                            className="save"
                            onClick={() => start("accept")}
                          >
                            {t.approve}
                          </button>
                        )}
                      </>
                    )}
                  </div>
                )}
              </section>
              {mode && (
                <form
                  key={mode}
                  className="exec-panel"
                  onSubmit={(e) => {
                    e.preventDefault();
                    void save(new FormData(e.currentTarget));
                  }}
                >
                  <h3>
                    {t.show} · {names[mode]}
                  </h3>
                  {mode === "assign" && (
                    <>
                      <div className="exec-pair">
                        {field("owner")}
                        {field("worker")}
                      </div>
                      <label>
                        {t.role}
                        <select name="role" defaultValue={plan?.role}>
                          {options(["person", "team", "ai"])}
                        </select>
                      </label>
                      {field("scope")}
                      {field("exclusions", true)}
                      {field("deliverable")}
                      <label>
                        {t.criteria} · {t.lines}
                        <textarea
                          name="criteria"
                          dir="auto"
                          required
                          defaultValue={plan?.criteria.join("\n")}
                        />
                      </label>
                      {plan?.dependencies.some((k) => !tasks[k]) && (
                        <p className="exec-warn">{t.missingDep}</p>
                      )}
                      {other.length > 0 && (
                        <fieldset className="exec-deps">
                          <legend>{t.dependencies}</legend>
                          {other.map((k) => (
                            <label key={k}>
                              <input
                                type="checkbox"
                                name="dependency"
                                value={k}
                                defaultChecked={plan?.dependencies.includes(k)}
                              />
                              <bdi>{title(k)}</bdi> ·{" "}
                              <bdi>{k.slice(2, 10)}</bdi>
                            </label>
                          ))}
                        </fieldset>
                      )}
                    </>
                  )}
                  {mode === "report" && plan && (
                    <>
                      <p>{t.hint}</p>
                      <label>
                        {t.progress}
                        <select name="progress">
                          {options(["reported", "merged"])}
                        </select>
                      </label>
                      {plan.criteria.map((criterion, i) => (
                        <section className="exec-check" key={i}>
                          <strong dir="auto">{criterion}</strong>
                          <label>
                            {t.result}
                            <select name={"result" + i}>
                              {options(["unknown", "pass", "fail"])}
                            </select>
                          </label>
                          <EvidencePicker
                            index={i}
                            evidence={evidence}
                            date={date}
                            rev={rev}
                          />
                        </section>
                      ))}
                    </>
                  )}
                  {mode === "assign" || mode === "report" ? (
                    <>
                      <p>{t.direction}</p>
                      <div className="exec-pair">
                        {field("next_step", true)}
                        {field("blocker", true)}
                      </div>
                      <p>{t.fresh}</p>
                    </>
                  ) : (
                    field("reason")
                  )}
                  <div className="actions">
                    <button type="submit" className="save">
                      {names[mode]}
                    </button>
                    <button type="button" onClick={() => start()}>
                      {t.cancel}
                    </button>
                  </div>
                </form>
              )}
              {status && (
                <p
                  role="status"
                  className={status === t.saved ? "ok" : "error"}
                >
                  {status}
                </p>
              )}
              {item.history.length > 0 && (
                <details key={id}>
                  <summary>
                    {t.history} · {number.format(item.history.length)}
                  </summary>
                  {[...item.history].reverse().map((e) => (
                    <section className="exec-panel" key={e.revision}>
                      {details(e)}
                    </section>
                  ))}
                </details>
              )}
            </>
          ) : (
            <p>{t.unavailable}</p>
          )}
        </>
      )}
      <details>
        <summary>{t.json}</summary>
        <pre dir="ltr">{JSON.stringify(data, null, 2)}</pre>
      </details>
    </fieldset>
  );
}
