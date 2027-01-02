import { useState } from "react";
import { HandoffSnapshots } from "./handoff-snapshots";
import { local } from "./desk-api";
import "./handoff-preview.css";

const t = {
  open: "Handoff preview",
  close: "Close preview",
  load: "Loading handoff scope…",
  loading: "Checking current revisions and evidence…",
  failed:
    "Preview unavailable. Check the task assignment and reload the scope.",
  stale:
    "The assignment or evidence changed. Reload the scope and select evidence again.",
  retry: "Reload scope",
  evidence: "Evidence to include",
  none: "No linked evidence or check references.",
  missing: "Unavailable or earlier revision",
  generate: "Generate preview",
  hint: "Select evidence to add to the task and assignment details. This preview stays local.",
  confirm: "I reviewed the exact text and recipient for a local copy.",
  storage: "The approved text is stored in this device's database.",
  approve: "Approve and save package",
  saved: "Package saved. Open it under Approved handoffs to copy the text.",
  saveFailed:
    "Save unconfirmed. Retry approval without changing the preview or refresh Approved handoffs.",
  text: "Handoff text",
  excluded: "Available references omitted",
  unavailable: "Unavailable or earlier references",
  revision: "Assignment state revision",
  limit: "Select up to 50 references.",
};

type Options = {
  project: string;
  task: string;
  worker: string;
  revision: number;
  stamp: string;
  evidence: {
    id: string;
    label: string;
    available: boolean;
    title?: string;
    revision?: number;
    date?: string;
  }[];
};
type Preview = {
  review: string;
  text: string;
  excluded: number;
  unavailable: number;
};

export function HandoffPreview({
  project,
  task,
  format,
}: {
  project: string;
  task: string;
  format: Intl.DateTimeFormat;
}) {
  const path = `/api/dashboard/${encodeURIComponent(project)}/tasks/${encodeURIComponent(task)}/handoff`;
  const [open, show] = useState(false);
  const [scope, setScope] = useState<Options>();
  const [selected, select] = useState<string[]>([]);
  const [preview, setPreview] = useState<Preview>();
  const [approvalId, setApprovalId] = useState("");
  const [confirmed, confirm] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, warn] = useState("");
  async function load() {
    show(true);
    setNotice("");
    confirm(false);
    setScope(undefined);
    setPreview(undefined);
    select([]);
    warn("");
    setBusy(true);
    try {
      setScope(await local(path));
    } catch {
      warn(t.failed);
    } finally {
      setBusy(false);
    }
  }
  async function generate() {
    if (!scope) return;
    setNotice("");
    confirm(false);
    setPreview(undefined);
    warn("");
    setBusy(true);
    try {
      setPreview(await local(path, { stamp: scope.stamp, evidence: selected }));
      setApprovalId(crypto.randomUUID());
    } catch (e) {
      setScope(undefined);
      warn(e instanceof Error && e.message === "409" ? t.stale : t.failed);
    } finally {
      setBusy(false);
    }
  }
  async function approve() {
    if (!scope || !preview || !confirmed) return;
    setBusy(true);
    warn("");
    setNotice("");
    try {
      await local(path + "/snapshots", {
        id: approvalId,
        approved: true,
        stamp: scope.stamp,
        evidence: selected,
        review: preview.review,
      });
      setPreview(undefined);
      confirm(false);
      setRefresh((n) => n + 1);
      setNotice(t.saved);
    } catch (e) {
      if (e instanceof Error && e.message === "409") {
        setScope(undefined);
        setPreview(undefined);
        warn(t.stale);
      } else {
        warn(t.saveFailed);
      }
    } finally {
      setBusy(false);
    }
  }
  if (!open) return <button onClick={load}>{t.open}</button>;
  return (
    <section className="handoff-preview" aria-label={t.open}>
      <h3>{t.open}</h3>
      <button disabled={busy} onClick={() => show(false)}>
        {t.close}
      </button>
      {busy && <p role="status">{scope ? t.loading : t.load}</p>}
      {error && <p role="alert">{error}</p>}
      {notice && <p role="status">{notice}</p>}
      {error && !busy && <button onClick={load}>{t.retry}</button>}
      {scope && (
        <>
          <p>
            <bdi>{scope.project}</bdi> · <bdi>{scope.task}</bdi> ·{" "}
            <bdi>{scope.worker}</bdi>
          </p>
          <p>
            {t.revision} · <bdi>{scope.revision}</bdi>
          </p>
          <p>{t.hint}</p>
          <fieldset disabled={busy}>
            <legend>{t.evidence}</legend>
            {!scope.evidence.length && <p>{t.none}</p>}
            {scope.evidence.map((row) => (
              <label key={row.id}>
                <input
                  type="checkbox"
                  checked={selected.includes(row.id)}
                  disabled={
                    !row.available ||
                    (selected.length >= 50 && !selected.includes(row.id))
                  }
                  onChange={(e) => {
                    setPreview(undefined);
                    setNotice("");
                    confirm(false);
                    select(
                      e.target.checked
                        ? [...selected, row.id]
                        : selected.filter((id) => id !== row.id),
                    );
                  }}
                />
                <span>
                  <bdi>{row.label}</bdi> ·{" "}
                  {row.available ? (
                    <>
                      <bdi>{row.title}</bdi> · #{row.revision}
                    </>
                  ) : (
                    t.missing
                  )}
                </span>
              </label>
            ))}
            {selected.length >= 50 && <p>{t.limit}</p>}
          </fieldset>
          <button disabled={busy} onClick={generate}>
            {t.generate}
          </button>
        </>
      )}
      {preview && (
        <section aria-label={t.text}>
          <h4>{t.text}</h4>
          <pre dir="auto" tabIndex={0}>
            {preview.text}
          </pre>
          <p>
            {t.excluded} · {preview.excluded} / {t.unavailable} ·{" "}
            {preview.unavailable}
          </p>
          <p>{t.storage}</p>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={busy}
              onChange={(e) => confirm(e.target.checked)}
            />
            {t.confirm}
          </label>
          <button disabled={busy || !confirmed} onClick={approve}>
            {t.approve}
          </button>
        </section>
      )}
      <HandoffSnapshots
        path={path + "/snapshots"}
        refresh={refresh}
        format={format}
      />
    </section>
  );
}
