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
  application: { revision: number; recorded: string } | null;
  application_blockers: string[];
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
  apply: "Apply approved change",
  confirmApply: "Confirm application",
  cancelApply: "Cancel application",
  applyHint: "Confirm this update to the current task direction.",
  applied: "Applied",
  applicationRevision: "Execution revision",
  blockedApplication: {
    stale_base: "The assignment changed. Prepare a fresh handoff and review.",
    changed_value: "The current value changed.",
    already_current: "The proposed value is already current.",
    missing_evidence: "A current citation is required.",
    unresolved_conflict: "Resolve competing proposals before applying.",
    outcome_reviewed: "Use execution review to reopen the verified outcome.",
  },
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
  onApplied,
}: {
  path: string;
  field: "next_step" | "blocker";
  review: DecisionReview;
  format: Intl.DateTimeFormat;
  refresh: () => Promise<void>;
  refreshing: boolean;
  onApplied: () => void;
}) {
  const [open, show] = useState(false);
  const [choice, choose] = useState<Choice | "">("");
  const [reason, explain] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const [confirming, confirmApplication] = useState(false);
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
      await local(path + "/decisions", { ...body, id: pending.current.id });
      show(false);
      await refresh();
    } catch (e) {
      fail(e instanceof Error && e.message === "409" ? t.stale : t.failed);
    } finally {
      setBusy(false);
    }
  }

  async function apply() {
    if (latest?.decision !== "approve" || review.application_blockers.length)
      return;
    setBusy(true);
    fail("");
    try {
      await local(path + "/application", {
        decision: latest.id,
        stamp: review.stamp,
        confirmed: true,
      });
      confirmApplication(false);
      onApplied();
      await refresh();
    } catch (e) {
      fail(
        e instanceof Error && e.message === "409"
          ? "Application blocked. Refresh the comparison to review current state."
          : "Application unconfirmed. Retry or refresh the comparison.",
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      {latest && (
        <p>
          <strong>
            {review.application ? t.applied : t.status[latest.decision]}
          </strong>{" "}
          · <bdi>{latest.reason}</bdi>
        </p>
      )}
      {review.application && (
        <p>
          {t.applicationRevision} <bdi>{review.application.revision}</bdi> ·{" "}
          <bdi>{format.format(new Date(review.application.recorded))}</bdi>
        </p>
      )}
      {!!review.application_blockers.length && (
        <p>
          {review.application_blockers
            .map(
              (k) =>
                t.blockedApplication[k as keyof typeof t.blockedApplication],
            )
            .join(" ")}
        </p>
      )}
      {latest?.decision === "approve" &&
        !review.application &&
        !review.application_blockers.length &&
        (confirming ? (
          <fieldset disabled={busy || refreshing}>
            <legend>{t.apply}</legend>
            <p>{t.applyHint}</p>
            {error && <p role="alert">{error}</p>}
            <button onClick={apply}>{t.confirmApply}</button>
            <button
              onClick={() => {
                confirmApplication(false);
                fail("");
              }}
            >
              {t.cancelApply}
            </button>
          </fieldset>
        ) : (
          <button
            disabled={refreshing}
            onClick={() => confirmApplication(true)}
          >
            {t.apply}
          </button>
        ))}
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
              {t.actions[row.decision]} ·{" "}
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
