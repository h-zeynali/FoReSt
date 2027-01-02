import { useRef, useState } from "react";
import { ReturnDecision, type DecisionReview } from "./handoff-return-decision";
import { local } from "./desk-api";

type Package = {
  id: string;
  version: number;
  recipient: string;
  evidence: { id: string; locator: string | null }[];
};
type Report = {
  id: string;
  packet: string;
  base: string;
  worker: string;
  report: string;
  received_at: string;
  stale: boolean;
  missing: string[];
};
type Difference = DecisionReview & {
  report: string;
  field: "next_step" | "blocker";
  before: string | null;
  current: string | null;
  proposed: string;
  blockers: string[];
  competing: string[];
  matching: string[];
};
type Review = {
  revision: string;
  packets: Package[];
  reports: Report[];
  differences: Difference[];
};

const t = {
  title: "Worker returns",
  close: "Close returns",
  refresh: "Refresh comparison",
  loading: "Loading current comparison…",
  unavailable: "Could not load worker returns for this assignment.",
  unconfirmed:
    "Save unconfirmed. Retry with the same report or refresh the comparison.",
  saved: "Report recorded. The task is unchanged.",
  empty: "Approve a handoff package before recording a return.",
  package: "Base package",
  identity: "Package ID",
  version: "Version",
  worker: "Reported author",
  report: "Original report",
  next: "Proposed next step",
  blocker: "Proposed blocker",
  evidence: "Citations from this package",
  missing: "Unavailable reference",
  record: "Record return",
  hint: "Paste the report as received. Only fill proposal fields for changes to compare.",
  history: "Recorded returns",
  emptyHistory: "No returns recorded yet.",
  revision: "Current task and execution revisions",
  stale: "Earlier base revision",
  gaps: "Unavailable citations",
  changes: "Proposed differences",
  base: "At handoff",
  current: "Current",
  proposed: "Proposed",
  none: "Empty",
  competing: "Competing return",
  matching: "Matching return",
  labels: {
    stale_base: "Base changed",
    changed_value: "Current value changed",
    already_current: "Already current",
    missing_evidence: "Missing evidence",
    finalized: "Review recorded",
  },
};

export function HandoffReturns({
  path,
  format,
  onApplied,
}: {
  path: string;
  format: Intl.DateTimeFormat;
  onApplied: () => void;
}) {
  const [open, show] = useState(false);
  const [review, setReview] = useState<Review>();
  const [packetId, select] = useState("");
  const [worker, author] = useState("");
  const [report, text] = useState("");
  const [next, nextStep] = useState("");
  const [blocker, setBlocker] = useState("");
  const [evidence, cite] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [notice, notify] = useState("");
  const [error, fail] = useState("");
  const pending = useRef<{ key: string; id: string } | undefined>(undefined);
  const packet = review?.packets.find((p) => p.id === packetId);
  async function refresh() {
    show(true);
    fail("");
    setBusy(true);
    try {
      const current: Review = await local(path);
      setReview(current);
      select((id) =>
        current.packets.some((p) => p.id === id)
          ? id
          : (current.packets[0]?.id ?? ""),
      );
    } catch {
      setReview(undefined);
      fail(t.unavailable);
    } finally {
      setBusy(false);
    }
  }

  async function record() {
    if (!packet || !worker.trim() || !report.trim()) return;
    const body = {
      packet: packet.id,
      confirmed: true,
      worker,
      report,
      next_step: next.trim() ? next : null,
      blocker: blocker.trim() ? blocker : null,
      evidence,
    };
    const key = JSON.stringify(body);
    if (pending.current?.key !== key)
      pending.current = { key, id: crypto.randomUUID() };
    setBusy(true);
    fail("");
    notify("");
    try {
      await local(path, { ...body, id: pending.current.id });
      pending.current = undefined;
      text("");
      nextStep("");
      setBlocker("");
      cite([]);
      notify(t.saved);
      await refresh();
    } catch {
      fail(t.unconfirmed);
    } finally {
      setBusy(false);
    }
  }

  if (!open) return <button onClick={refresh}>{t.title}</button>;
  return (
    <section className="handoff-preview" aria-label={t.title}>
      <h4>{t.title}</h4>
      <div className="actions">
        <button disabled={busy} onClick={() => show(false)}>
          {t.close}
        </button>
        <button disabled={busy} onClick={refresh}>
          {t.refresh}
        </button>
      </div>
      {error && <p role="alert">{error}</p>}
      {busy && <p role="status">{t.loading}</p>}
      {notice && <p role="status">{notice}</p>}
      {review && !packet && <p>{t.empty}</p>}
      {packet && (
        <fieldset disabled={busy}>
          <legend>{t.record}</legend>
          <label>
            {t.package}
            <select
              value={packet.id}
              onChange={(e) => {
                select(e.target.value);
                cite([]);
              }}
            >
              {review?.packets.map((p) => (
                <option key={p.id} value={p.id}>
                  {t.version} {p.version} · {p.recipient}
                </option>
              ))}
            </select>
          </label>
          <p>
            {t.identity} · <bdi>{packet.id}</bdi>
          </p>
          <p>{t.hint}</p>
          <label>
            {t.worker}
            <input
              dir="auto"
              maxLength={200}
              value={worker}
              onChange={(e) => author(e.target.value)}
            />
          </label>
          <label>
            {t.report}
            <textarea
              dir="auto"
              maxLength={24000}
              value={report}
              onChange={(e) => text(e.target.value)}
            />
          </label>
          <label>
            {t.next}
            <input
              dir="auto"
              maxLength={2000}
              value={next}
              onChange={(e) => nextStep(e.target.value)}
            />
          </label>
          <label>
            {t.blocker}
            <input
              dir="auto"
              maxLength={2000}
              value={blocker}
              onChange={(e) => setBlocker(e.target.value)}
            />
          </label>
          {packet.evidence.length > 0 && (
            <fieldset>
              <legend>{t.evidence}</legend>
              {packet.evidence.map((ref) => (
                <label key={ref.id}>
                  <input
                    type="checkbox"
                    checked={evidence.includes(ref.id)}
                    onChange={(e) =>
                      cite(
                        e.target.checked
                          ? [...evidence, ref.id]
                          : evidence.filter((id) => id !== ref.id),
                      )
                    }
                  />
                  <span>
                    <bdi>{ref.id}</bdi> · <bdi>{ref.locator ?? t.missing}</bdi>
                  </span>
                </label>
              ))}
            </fieldset>
          )}
          <button onClick={record} disabled={!worker.trim() || !report.trim()}>
            {t.record}
          </button>
        </fieldset>
      )}
      {review && (
        <section aria-label={t.history}>
          <h5>{t.history}</h5>
          <p>
            {t.revision} · <bdi>{review.revision}</bdi>
          </p>
          {!review.reports.length && <p>{t.emptyHistory}</p>}
          {review.reports.map((r) => (
            <details key={r.id}>
              <summary>
                <bdi>{r.worker}</bdi> ·{" "}
                <bdi>{format.format(new Date(r.received_at))}</bdi>
                {r.stale && " · " + t.stale}
              </summary>
              <p>
                {t.identity} · <bdi>{r.packet}</bdi>
              </p>
              <pre dir="auto">{r.report}</pre>
              {!!r.missing.length && (
                <p>
                  {t.gaps} · <bdi>{r.missing.join(", ")}</bdi>
                </p>
              )}
              {review.differences
                .filter((d) => d.report === r.id)
                .map((d) => (
                  <section
                    key={d.field}
                    className="dash-evidence"
                    aria-label={t.changes}
                  >
                    <strong>
                      {d.field === "next_step" ? t.next : t.blocker}
                    </strong>
                    <p>
                      {t.base} · <bdi>{d.before ?? t.none}</bdi>
                    </p>
                    <p>
                      {t.current} · <bdi>{d.current ?? t.none}</bdi>
                    </p>
                    <p>
                      {t.proposed} · <bdi>{d.proposed}</bdi>
                    </p>
                    {!!d.blockers.length && (
                      <p>
                        {d.blockers
                          .map((k) => t.labels[k as keyof typeof t.labels])
                          .join(" · ")}
                      </p>
                    )}
                    {!!d.competing.length && (
                      <p>
                        {t.competing} ·{" "}
                        <bdi>
                          {d.competing
                            .map(
                              (id) =>
                                review.reports.find((peer) => peer.id === id)
                                  ?.worker ?? id,
                            )
                            .join(", ")}
                        </bdi>
                      </p>
                    )}
                    {!!d.matching.length && (
                      <p>
                        {t.matching} · {d.matching.length}
                      </p>
                    )}
                    <ReturnDecision
                      key={d.stamp}
                      path={path + "/" + r.id}
                      field={d.field}
                      review={d}
                      format={format}
                      refresh={refresh}
                      refreshing={busy}
                      onApplied={onApplied}
                    />
                  </section>
                ))}
            </details>
          ))}
        </section>
      )}
    </section>
  );
}
