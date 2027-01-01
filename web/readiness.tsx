import { useEffect, useRef, useState } from "react";
import { local } from "./desk-api";
import { projectId } from "./scope";
import "./readiness.css";

const t = {
  title: "Readiness assessment",
  close: "Close",
  choose: "Choose a project with Change scope.",
  loading: "Loading assignments…",
  empty: "Create an assignment in Execution state to review it here.",
  reload: "Reload",
  failed: "Could not load the assessment. Try again.",
  stale:
    "The report or its evidence refers to a different revision. Reload and prepare a fresh review.",
  invalid: "Check the report format, criterion IDs and citations.",
  task: "Assignment",
  decisions: "Include decisions",
  noDecisions: "No decision selected for review.",
  handoff: "Earlier handoff revision (optional)",
  prepare: "Prepare review",
  unknown: "Unknown",
  editable: "Editable review prompt",
  taskRevision: "Reviewed revision",
  asOf: "Recorded",
  handoffState: "Handoff",
  current: "Current",
  outdated: "Outdated",
  paste: "Returned report (JSON)",
  example: "Use report template",
  compare: "Compare report",
  reportHint:
    "Paste the structured findings from a human or AI reviewer. Keep the project, task and revision from this review.",
  incomplete: "Further review needed",
  ready: "Ready for next-step review",
  accepted: "Owner acceptance recorded",
  pending: "Owner acceptance pending",
  criteria: "Criteria and evidence",
  noEvidence: "Missing evidence",
  view: "Evidence reference",
  reviewer: "Reviewer",
  source: "Recorded evidence",
  worker: "Returned finding",
  next: "Next check",
  owner: "Responsible owner",
  gates: "Open execution checks",
  waiting: "Waiting for a prerequisite",
  use: "Copy or edit this prompt for the reviewer.",
};
const labels: Record<string, string> = {
  verified: "Verified",
  unmet: "Unmet",
  conflicting: "Conflicting",
  unknown: "Unknown",
  inapplicable: "Inapplicable",
  critical: "Critical",
  high: "High",
  medium: "Medium",
  low: "Low",
  missing: "Missing evidence",
  unavailable: "Evidence unavailable",
  changed: "Evidence changed",
  unverified: "Evidence awaits owner verification",
  task_changed: "Task changed",
  no_report: "No report",
  fail: "Failed check",
  blocked: "Blocked",
  dependency_changed: "Dependency changed",
};
type Criterion = { id: string; expected: string; owner: string | null };
type Evidence = {
  id: string;
  criterion: string | null;
  locator: string;
  text: string;
  result: string;
};
type Finding = {
  claim: string;
  severity: string;
  actual: string;
  correction: string;
  citations: string[];
};
type Result = {
  criterion: Criterion;
  status: string;
  next_check: string;
  claims: Finding[];
};
type Packet = {
  target: { project: string; task: string; revision: string };
  as_of: string;
  criteria: Criterion[];
  evidence: Evidence[];
  handoff: "current" | "stale" | "unknown";
  decisions_missing: boolean;
  gaps: string[];
  check_gaps: Record<string, string>;
  waiting: string[];
  accepted: boolean;
  prompt: string;
  sample: object;
};
type Outcome = { results: Result[]; ready: boolean; reviewer: string };
type Options = {
  tasks: Record<string, string>;
  decisions: Record<string, string>;
};
const path = "/api/readiness";

export function Readiness({ format }: { format: Intl.DateTimeFormat }) {
  const ref = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    if (open) ref.current?.showModal();
  }, [open]);
  return (
    <>
      <button onClick={() => setOpen(true)}>{t.title}</button>
      {open && (
        <dialog
          className="linked execution readiness"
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

function Workspace({ format }: { format: Intl.DateTimeFormat }) {
  const [options, setOptions] = useState<Options>();
  const [task, setTask] = useState("");
  const [decisions, select] = useState<string[]>([]);
  const [handoff, setHandoff] = useState("");
  const [packet, setPacket] = useState<Packet>();
  const [prompt, editPrompt] = useState("");
  const [report, editReport] = useState("");
  const [result, setResult] = useState<Outcome>();
  const [status, message] = useState("");
  const [busy, lock] = useState(false);
  const [needsReload, markStale] = useState(false);

  function clear() {
    setPacket(undefined);
    setResult(undefined);
    message("");
  }

  async function load() {
    lock(true);
    clear();
    try {
      const current: Options = await local(path);
      setOptions(current);
      setTask((prev) =>
        Object.hasOwn(current.tasks, prev)
          ? prev
          : (Object.keys(current.tasks)[0] ?? ""),
      );
      select((prev) =>
        prev.filter((key) => Object.hasOwn(current.decisions, key)),
      );
      markStale(false);
    } catch {
      setOptions(undefined);
      message(t.failed);
    } finally {
      lock(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);

  const inputs = { task, decisions, handoff_revision: handoff.trim() || null };
  async function request(compare = false) {
    lock(true);
    message("");
    setResult(undefined);
    try {
      if (compare) {
        const parsed: unknown = JSON.parse(report);
        setResult(
          await local(path + "/compare", { ...inputs, report: parsed }),
        );
      } else {
        const data: Packet = await local(path + "/preview", inputs);
        setPacket(data);
        editPrompt(data.prompt);
      }
    } catch (error) {
      const code = error instanceof Error ? error.message : "";
      if (code === "409" || code === "404") {
        setPacket(undefined);
        markStale(true);
        message(t.stale);
      } else
        message(
          code === "422" || error instanceof SyntaxError ? t.invalid : t.failed,
        );
    } finally {
      lock(false);
    }
  }

  const evidence = (ref: Evidence) => (
    <div key={ref.id}>
      <strong>
        <bdi>{ref.id}</bdi> · {t.view}
      </strong>
      <p dir="auto">{ref.locator}</p>
      <p dir="auto">{ref.text}</p>
    </div>
  );
  return (
    <fieldset className="core" disabled={busy}>
      <div className="exec-line">
        <button onClick={load}>{t.reload}</button>
        {busy && <span role="status">{t.loading}</span>}
      </div>
      {status && (
        <p role="status" className="exec-warn">
          {status}
        </p>
      )}
      {options &&
        (!Object.keys(options.tasks).length ? (
          <p>{t.empty}</p>
        ) : (
          <form
            onSubmit={(e) => {
              e.preventDefault();
              clear();
              void request();
            }}
          >
            <label>
              {t.task}
              <select
                value={task}
                onChange={(e) => {
                  setTask(e.target.value);
                  clear();
                }}
              >
                {Object.entries(options.tasks).map(([k, name]) => (
                  <option key={k} value={k}>
                    {name} · {k.slice(2, 10)}
                  </option>
                ))}
              </select>
            </label>
            {!!Object.keys(options.decisions).length && (
              <fieldset className="exec-deps">
                <legend>{t.decisions}</legend>
                {Object.entries(options.decisions).map(([k, name]) => (
                  <label key={k}>
                    <input
                      type="checkbox"
                      checked={decisions.includes(k)}
                      onChange={(e) => {
                        select(
                          e.target.checked
                            ? [...decisions, k]
                            : decisions.filter((id) => id !== k),
                        );
                        clear();
                      }}
                    />
                    <bdi>{name}</bdi> · <bdi>{k.slice(2, 10)}</bdi>
                  </label>
                ))}
              </fieldset>
            )}
            <label>
              {t.handoff}
              <input
                dir="ltr"
                maxLength={150}
                value={handoff}
                onChange={(e) => {
                  setHandoff(e.target.value);
                  clear();
                }}
              />
            </label>
            <button type="submit" className="save" disabled={needsReload}>
              {t.prepare}
            </button>
          </form>
        ))}
      {packet && (
        <>
          <section className="exec-panel">
            <h3>{t.taskRevision}</h3>
            <code dir="ltr">{packet.target.revision}</code>
            <p>
              {t.asOf} · {format.format(new Date(packet.as_of))}
            </p>
            <p>
              {t.handoffState} ·{" "}
              {packet.handoff === "stale"
                ? t.outdated
                : packet.handoff === "current"
                  ? t.current
                  : t.unknown}
            </p>
            {packet.decisions_missing && <p>{t.noDecisions}</p>}
            {packet.gaps.length > 0 && (
              <p className="exec-warn">
                {t.gates} · {packet.gaps.map((g) => labels[g] ?? g).join(" · ")}
              </p>
            )}
            {packet.waiting.length > 0 && (
              <p className="exec-warn">{t.waiting}</p>
            )}
            <h4>{t.criteria}</h4>
            {packet.criteria.map((c) => (
              <section className="exec-check" key={c.id}>
                <div className="exec-line">
                  <strong>
                    <bdi>{c.id}</bdi> · <bdi>{c.expected}</bdi>
                  </strong>
                  {packet.check_gaps[c.id] && (
                    <span>{labels[packet.check_gaps[c.id]]}</span>
                  )}
                </div>
                {packet.evidence
                  .filter((e) => e.criterion === c.id)
                  .map(evidence)}
              </section>
            ))}
            {packet.evidence.filter((e) => !e.criterion).map(evidence)}
          </section>
          <label>
            {t.editable}
            <textarea
              rows={9}
              dir="auto"
              value={prompt}
              onChange={(e) => editPrompt(e.target.value)}
            />
          </label>
          <p>{t.use}</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              void request(true);
            }}
          >
            <p>{t.reportHint}</p>
            <button
              type="button"
              disabled={!!report.trim()}
              onClick={() => editReport(JSON.stringify(packet.sample, null, 2))}
            >
              {t.example}
            </button>
            <label>
              {t.paste}
              <textarea
                required
                rows={10}
                dir="auto"
                maxLength={480000}
                value={report}
                onChange={(e) => {
                  editReport(e.target.value);
                  setResult(undefined);
                }}
              />
            </label>
            <button className="save">{t.compare}</button>
          </form>
          {result && (
            <section className="exec-panel" aria-live="polite">
              <div className="exec-line">
                <h3>{result.ready ? t.ready : t.incomplete}</h3>
                <span className={packet.accepted ? "exec-ok" : "exec-wait"}>
                  {packet.accepted ? t.accepted : t.pending}
                </span>
              </div>
              <p>
                {t.reviewer} · <bdi>{result.reviewer}</bdi>
              </p>
              {result.results.map((r) => (
                <section className="exec-check" key={r.criterion.id}>
                  <div className="exec-line">
                    <strong>
                      <bdi>{r.criterion.expected}</bdi>
                    </strong>
                    <strong>{labels[r.status]}</strong>
                  </div>
                  {r.claims.map((finding, i) => (
                    <div key={i}>
                      <p>
                        {t.worker} · {labels[finding.severity]} ·{" "}
                        {labels[finding.claim]} ·{" "}
                        <bdi>{finding.citations.join(", ")}</bdi>
                      </p>
                      <p dir="auto">{finding.actual}</p>
                      {finding.correction && (
                        <p dir="auto">{finding.correction}</p>
                      )}
                    </div>
                  ))}
                  <p>
                    {t.next} · {r.next_check}
                  </p>
                  {r.criterion.owner && (
                    <p>
                      {t.owner} · <bdi>{r.criterion.owner}</bdi>
                    </p>
                  )}
                </section>
              ))}
            </section>
          )}
        </>
      )}
    </fieldset>
  );
}
