import { useEffect, useRef, useState } from "react";
import { local } from "./desk-api";
import { projectId } from "./scope";
import "./linked-knowledge.css";

const t = {
  title: "Linked knowledge",
  close: "Close",
  choose: "Choose a project with Change scope to explore linked knowledge.",
  loading: "Loading project…",
  refresh: "Reload",
  failed: "Could not load this project. Check the server and retry.",
  stale:
    "Project or access changed, or this link already exists. Reload to review again.",
  failedSave:
    "Save unconfirmed. Retry without edits or reload to check the history.",
  invalid: "Check the record, reference and relationship before saving.",
  saved: "Saved locally.",
  add: "New record",
  revise: "Revise record",
  replace: "Replace decision",
  cancel: "Cancel",
  kind: "Record type",
  text: "Statement",
  why: "Decision rationale",
  detail: "Reference or notes (optional)",
  ref: "Evidence reference (report, commit or location)",
  save: "Confirm record",
  search: "Find records",
  empty: "No matching records in this view.",
  first: "Select a record or add one to this project.",
  link: "Add link",
  relation: "Relationship",
  target: "Related record",
  confirm: "Confirm link",
  remove: "Remove link",
  confirmRemove: "Confirm removal",
  removed: "Removed",
  pick: "Choose a record",
  gap: "Evidence unavailable",
  archived: "Archived",
  history: "Revision history",
  connected: "Connections",
  none: "No current links. Connect this record to a requirement, decision or result.",
  versions: "Linked revisions",
  prior: "Earlier revision linked",
  capture: "Capture",
  active: "Current",
  earlier: "Earlier",
  past: "Removed links",
  restricted:
    "An endpoint is no longer available. Review project and source access.",
  entered: "Project record",
  item: "Knowledge & context",
  task: "Tasks",
  current: "Project",
};
const kinds = {
  goal: "Goal",
  feature: "Feature",
  requirement: "Requirement",
  criterion: "Criterion",
  component: "Component",
  decision: "Decision",
  pr: "Pull request",
  deliverable: "Deliverable",
  test: "Test result",
  evidence: "Evidence",
};
const relations = {
  requires: ["Requires", "Required by"],
  implements: ["Implements", "Implemented by"],
  supports: ["Supports", "Supported by"],
  verifies: ["Verifies", "Verified by"],
  depends: ["Depends on", "Dependency of"],
  informs: ["Informs", "Informed by"],
};
const views = [
  {
    name: "Product",
    hint: "Goals, features and product decisions",
    types: ["goal", "feature", "decision", "proposal", "question"],
  },
  {
    name: "Architecture",
    hint: "Requirements, criteria, components and decisions",
    types: ["requirement", "criterion", "component", "decision", "assumption"],
  },
  {
    name: "Execution",
    hint: "Deliverables, tasks and outcome evidence",
    types: [
      "pr",
      "deliverable",
      "task",
      "test",
      "evidence",
      "observation",
      "fact",
      "event",
    ],
  },
  {
    name: "History",
    hint: "All records, including earlier decisions and archived items",
    types: [],
  },
];
type Version = {
  rev: number;
  kind: string;
  text: string;
  detail: string;
  date: string;
  capture?: string;
  origin?: string;
};
type Entry = { versions: Version[]; archived?: boolean };
type Edge = {
  seq: number;
  source: string;
  target: string;
  source_rev: number;
  target_rev: number;
  relation: keyof typeof relations;
  date: string;
  removed?: string;
};
type Graph = {
  name: string;
  stamp: string;
  nodes: Record<string, Entry | null>;
  links: Edge[];
};
type Mode = "add" | "edit" | "link" | number;
const path = "/api/linked-knowledge";
const latest = (entry: Entry | null) => entry?.versions.at(-1);
const label = (kind: string) => (kinds as Record<string, string>)[kind] ?? kind;
const normalize = (value: string) => value.normalize("NFC").toLowerCase();

export function LinkedKnowledge({ format }: { format: Intl.DateTimeFormat }) {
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
          className="linked"
          aria-label={t.title}
          ref={ref}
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
  const [graph, setGraph] = useState<Graph>();
  const [view, setView] = useState(0);
  const [filter, setFilter] = useState("");
  const [selected, select] = useState("");
  const [mode, edit] = useState<Mode>();
  const [busy, lock] = useState(false);
  const [status, message] = useState("");
  const detail = useRef<HTMLDivElement>(null);
  const retry = useRef<{ key: string; id: string } | null>(null);
  const date = (value: string) => format.format(new Date(value));

  async function load() {
    lock(true);
    message("");
    try {
      setGraph(await local(path));
      edit(undefined);
      retry.current = null;
    } catch {
      setGraph(undefined);
      message(t.failed);
    } finally {
      lock(false);
    }
  }
  useEffect(() => {
    void load();
  }, []);

  function focus(id: string) {
    select(id);
    edit(undefined);
    message("");
    requestAnimationFrame(() => detail.current?.focus());
  }
  async function save(change: object, created = false) {
    if (!graph || busy) return;
    const body = { ...change, stamp: graph.stamp, approved: true };
    const key = JSON.stringify(body);
    if (retry.current?.key !== key)
      retry.current = { key, id: crypto.randomUUID() };
    const id = retry.current.id;
    lock(true);
    message("");
    try {
      const result: Graph = await local(path, { ...body, id });
      setGraph(result);
      retry.current = null;
      const next = created ? "r:" + id : selected;
      if (created) {
        setFilter("");
        setView(
          views.findIndex(
            (v) =>
              !v.types.length ||
              v.types.includes(latest(result.nodes[next])!.kind),
          ),
        );
      }
      focus(next);
      message(t.saved);
    } catch (error) {
      const code = error instanceof Error ? error.message : "";
      if (code === "409" || code === "404") {
        setGraph(undefined);
        message(t.stale);
      } else message(code === "422" ? t.invalid : t.failedSave);
    } finally {
      lock(false);
    }
  }
  if (!graph)
    return (
      <div role="status">
        {status || t.loading}{" "}
        {!busy && <button onClick={load}>{t.refresh}</button>}
      </div>
    );
  const { nodes, links } = graph;
  const entry = nodes[selected];
  const version = latest(entry);
  const keys = Object.keys(nodes).sort((a, b) =>
    (latest(nodes[b])?.date ?? "").localeCompare(latest(nodes[a])?.date ?? ""),
  );
  const visible = keys.filter((id) => {
    const v = latest(nodes[id]);
    const types = views[view].types;
    return (
      (!types.length ||
        (v && types.includes(v.kind) && !nodes[id]?.archived)) &&
      normalize(
        [id, v?.text, v?.detail, v && label(v.kind)].join(" "),
      ).includes(normalize(filter.trim()))
    );
  });
  const related = links
    .filter((e) => [e.source, e.target].includes(selected))
    .reverse();
  const active = related.filter((e) => !e.removed);
  const removed = related.filter((e) => e.removed);
  const describe = (id: string) => {
    const v = latest(nodes[id]);
    return v ? label(v.kind) + " · " + v.text : t.gap;
  };
  function connection(e: Edge) {
    const forward = selected === e.source;
    const other = forward ? e.target : e.source;
    const from = nodes[e.source]?.versions.find((v) => v.rev === e.source_rev);
    const to = nodes[e.target]?.versions.find((v) => v.rev === e.target_rev);
    const changed =
      from !== latest(nodes[e.source]) || to !== latest(nodes[e.target]);
    return (
      <section className="lk-edge" key={e.seq}>
        <div className="lk-line">
          <span>
            {relations[e.relation][forward ? 0 : 1]} · {date(e.date)}
          </span>
          {!e.removed && mode !== e.seq && (
            <button onClick={() => edit(e.seq)}>{t.remove}</button>
          )}
        </div>
        <button
          className="lk-go"
          dir="auto"
          disabled={!nodes[other]}
          onClick={() => focus(other)}
        >
          {describe(other)}
        </button>
        {from && to ? (
          <details>
            <summary>
              {t.versions} · {changed ? t.prior : t.active}
            </summary>
            {[from, to].map((v, i) => (
              <div key={i}>
                <bdi>#{v.rev}</bdi> · {date(v.date)}
                <p dir="auto">{v.text}</p>
                {v.detail && <p dir="auto">{v.detail}</p>}
              </div>
            ))}
          </details>
        ) : (
          <p>{t.restricted}</p>
        )}
        {e.removed && (
          <p>
            {t.removed} · {date(e.removed)}
          </p>
        )}
        {mode === e.seq && (
          <div className="actions">
            <button
              className="save"
              onClick={() => save({ action: "remove", link: e.seq })}
            >
              {t.confirmRemove}
            </button>
            <button onClick={() => edit(undefined)}>{t.cancel}</button>
          </div>
        )}
      </section>
    );
  }
  return (
    <fieldset className="core" disabled={busy}>
      <div className="lk-line">
        <strong>
          {t.current} · <bdi>{graph.name}</bdi>
        </strong>
        <div>
          <button onClick={load}>{t.refresh}</button>{" "}
          <button
            className="save"
            onClick={() => {
              focus("");
              edit("add");
            }}
          >
            {t.add}
          </button>
        </div>
      </div>
      <div className="lk-tabs">
        {views.map((v, i) => (
          <button
            key={i}
            aria-pressed={i === view}
            onClick={() => {
              setView(i);
              setFilter("");
              message("");
            }}
          >
            {v.name}
          </button>
        ))}
      </div>
      <p className="lk-note">{views[view].hint}</p>
      <div className="lk-layout">
        <div>
          <input
            type="search"
            dir="auto"
            aria-label={t.search}
            placeholder={t.search}
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
          <div className="lk-list">
            {visible.map((id) => {
              const v = latest(nodes[id]);
              return (
                <button
                  key={id}
                  aria-pressed={id === selected}
                  onClick={() => focus(id)}
                >
                  {v && (
                    <span>
                      {label(v.kind)} · {date(v.date)}
                    </span>
                  )}
                  <bdi>{v?.text ?? t.gap}</bdi>
                </button>
              );
            })}
            {!visible.length && <p>{t.empty}</p>}
          </div>
        </div>
        <div className="lk-detail" tabIndex={-1} ref={detail}>
          {status && (
            <p role="status" className={status === t.saved ? "ok" : "error"}>
              {status}
            </p>
          )}
          {mode === "add" || mode === "edit" ? (
            <RecordForm
              key={mode}
              initial={mode === "edit" ? version : undefined}
              save={(values) =>
                save(
                  {
                    action: "record",
                    record: mode === "edit" ? selected : null,
                    ...values,
                  },
                  mode === "add",
                )
              }
              cancel={() => edit(undefined)}
            />
          ) : !selected ? (
            <p className="empty">{t.first}</p>
          ) : (
            <>
              {version && entry ? (
                <div className="lk-current">
                  <span>
                    {label(version.kind)} · {date(version.date)} · #
                    {version.rev} ·{" "}
                    {selected.startsWith("k:")
                      ? t.item
                      : selected.startsWith("t:")
                        ? t.task
                        : t.entered}
                  </span>
                  <h3 dir="auto">{version.text}</h3>
                  {entry.archived && <strong>{t.archived}</strong>}
                  {version.detail && <p dir="auto">{version.detail}</p>}
                  {version.capture && (
                    <p>
                      {t.capture} · <bdi>{version.capture}</bdi>
                    </p>
                  )}
                  {version.origin && <p dir="auto">{version.origin}</p>}
                  <code dir="ltr">{selected}</code>
                  <details key={selected}>
                    <summary>
                      {t.history} · {entry.versions.length}
                    </summary>
                    {entry.versions
                      .slice()
                      .reverse()
                      .map((v) => (
                        <section key={v.rev}>
                          <b>
                            {v === version ? t.active : t.earlier} · #{v.rev} ·{" "}
                            {date(v.date)}
                          </b>
                          <p dir="auto">{v.text}</p>
                          <p dir="auto">{v.detail}</p>
                        </section>
                      ))}
                  </details>
                  {mode === undefined && (
                    <div className="actions">
                      {!entry.archived && (
                        <button className="save" onClick={() => edit("link")}>
                          {t.link}
                        </button>
                      )}
                      {selected.startsWith("r:") && (
                        <button onClick={() => edit("edit")}>
                          {version.kind === "decision" ? t.replace : t.revise}
                        </button>
                      )}
                    </div>
                  )}
                </div>
              ) : (
                <p>{t.restricted}</p>
              )}
              {mode === "link" && (
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    void save({
                      action: "link",
                      source: selected,
                      ...Object.fromEntries(new FormData(e.currentTarget)),
                    });
                  }}
                >
                  <label>
                    {t.relation}
                    <select name="relation">
                      {Object.entries(relations).map(([k, v]) => (
                        <option key={k} value={k}>
                          {v[0]}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    {t.target}
                    <select name="target" required defaultValue="">
                      <option value="" disabled>
                        {t.pick}
                      </option>
                      {keys
                        .filter(
                          (k) =>
                            k !== selected && nodes[k] && !nodes[k]?.archived,
                        )
                        .map((k) => (
                          <option key={k} value={k}>
                            {describe(k).slice(0, 100)} · {k.slice(2, 10)}
                          </option>
                        ))}
                    </select>
                  </label>
                  <div className="actions">
                    <button type="submit" className="save">
                      {t.confirm}
                    </button>
                    <button type="button" onClick={() => edit(undefined)}>
                      {t.cancel}
                    </button>
                  </div>
                </form>
              )}
              <h3>
                {t.connected} · {active.length}
              </h3>
              {active.length ? (
                active.map(connection)
              ) : (
                <p className="lk-note">{t.none}</p>
              )}
              {!!removed.length && (
                <details>
                  <summary>
                    {t.past} · {removed.length}
                  </summary>
                  {removed.map(connection)}
                </details>
              )}
            </>
          )}
        </div>
      </div>
    </fieldset>
  );
}

function RecordForm({
  initial,
  save,
  cancel,
}: {
  initial?: Version;
  save: (values: object) => void;
  cancel: () => void;
}) {
  const [kind, pick] = useState(initial?.kind ?? "requirement");
  const required = ["pr", "test", "decision", "evidence"].includes(kind);
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const data = new FormData(e.currentTarget);
        save({ kind, text: data.get("text"), detail: data.get("detail") });
      }}
    >
      <h3>{initial ? (kind === "decision" ? t.replace : t.revise) : t.add}</h3>
      <label>
        {t.kind}
        <select
          value={kind}
          disabled={!!initial}
          onChange={(e) => pick(e.target.value)}
        >
          {Object.entries(kinds).map(([k, v]) => (
            <option key={k} value={k}>
              {v}
            </option>
          ))}
        </select>
      </label>
      <label>
        {t.text}
        <textarea
          dir="auto"
          required
          maxLength={4000}
          name="text"
          defaultValue={initial?.text}
        />
      </label>
      <label>
        {kind === "decision" ? t.why : required ? t.ref : t.detail}
        <textarea
          name="detail"
          dir="auto"
          required={required}
          maxLength={4000}
          defaultValue={initial?.detail}
        />
      </label>
      <div className="actions">
        <button type="submit" className="save">
          {t.save}
        </button>
        <button type="button" onClick={cancel}>
          {t.cancel}
        </button>
      </div>
    </form>
  );
}
