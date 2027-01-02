import { useRef, useState } from "react";
import { local } from "./desk-api";

type Choice = "approve" | "reject" | "postpone";
type Receipt = {
  id: string;
  decision: Choice;
  reason: string;
  revision: string;
  recorded: string;
};
export type DecisionReview = {
  stamp: string;
  finalized: boolean;
  blockers: string[];
  approval_blockers: string[];
  decision_history: Receipt[];
};

const t = {
  review: "Review proposal",
  cancel: "Cancel review",
  choice: "Decision",
  select: "Choose a decision",
  reason: "Decision reason",
  confirm: "Record decision",
  boundary: "This records the review decision. The task value stays as shown.",
  failed:
    "Save unconfirmed. Retry the same decision or refresh the comparison.",
  stale:
    "Review changed or approval is blocked. Refresh comparison before deciding.",
  history: "Decision history",
  revision: "Reviewed revision",
  actions: { approve: "Approve", reject: "Reject", postpone: "Postpone" },
  status: {
    approve: "Approved · awaiting application",
    reject: "Rejected",
    postpone: "Postponed",
  },
  blocks: {
    unresolved_conflict: "Resolve competing proposals before approval.",
    approval_exists:
      "This field already has an approval at the current revision.",
  },
};

export function ReturnDecision({
  path,
  field,
  review,
  format,
  refresh,
  refreshing,
}: {
  path: string;
  field: "next_step" | "blocker";
  review: DecisionReview;
  format: Intl.DateTimeFormat;
  refresh: () => Promise<void>;
  refreshing: boolean;
}) {
  const [open, show] = useState(false);
  const [choice, choose] = useState<Choice | "">("");
  const [reason, explain] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const pending = useRef<{ key: string; id: string } | undefined>(undefined);
  const latest = review.decision_history.at(-1);
  const blocked = !!(review.blockers.length || review.approval_blockers.length);

  async function save() {
    if (!choice || !reason.trim() || (choice === "approve" && blocked)) return;
    const body = {
      field,
      decision: choice,
      confirmed: true,
      reason,
      stamp: review.stamp,
    };
    const key = JSON.stringify(body);
    if (pending.current?.key !== key)
      pending.current = { key, id: crypto.randomUUID() };
    setBusy(true);
    fail("");
    try {
      await local(path, { ...body, id: pending.current.id });
      show(false);
      await refresh();
    } catch (e) {
      fail(e instanceof Error && e.message === "409" ? t.stale : t.failed);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      {latest && (
        <p>
          <strong>{t.status[latest.decision]}</strong> ·{" "}
          <bdi>{latest.reason}</bdi>
        </p>
      )}
      {!!review.approval_blockers.length && (
        <p>
          {review.approval_blockers
            .map((k) => t.blocks[k as keyof typeof t.blocks])
            .join(" ")}
        </p>
      )}
      {!!review.decision_history.length && (
        <details>
          <summary>
            {t.history} ({review.decision_history.length})
          </summary>
          {review.decision_history.map((row) => (
            <p key={row.id}>
              {t.status[row.decision]} ·{" "}
              <bdi>{format.format(new Date(row.recorded))}</bdi> · {t.revision}{" "}
              <bdi>{row.revision}</bdi> · <bdi>{row.reason}</bdi>
            </p>
          ))}
        </details>
      )}
      {!review.finalized &&
        (!open ? (
          <button disabled={refreshing} onClick={() => show(true)}>
            {t.review}
          </button>
        ) : (
          <fieldset disabled={busy || refreshing}>
            <legend>{t.review}</legend>
            <label>
              {t.choice}
              <select
                aria-label={t.choice}
                value={choice}
                onChange={(e) => choose(e.target.value as Choice | "")}
              >
                <option value="">{t.select}</option>
                {Object.entries(t.actions).map(([v, label]) => (
                  <option
                    key={v}
                    value={v}
                    disabled={v === "approve" && blocked}
                  >
                    {label}
                  </option>
                ))}
              </select>
            </label>
            <label>
              {t.reason}
              <input
                dir="auto"
                maxLength={2000}
                value={reason}
                onChange={(e) => explain(e.target.value)}
              />
            </label>
            <p>{t.boundary}</p>
            {error && <p role="alert">{error}</p>}
            <button
              disabled={
                !choice || !reason.trim() || (choice === "approve" && blocked)
              }
              onClick={save}
            >
              {t.confirm}
            </button>
            <button
              onClick={() => {
                show(false);
                fail("");
              }}
            >
              {t.cancel}
            </button>
          </fieldset>
        ))}
    </>
  );
}
