import { useRef, useState } from "react";
import {
  local,
  type Answer,
  type Suggestion,
  type SavedReview,
} from "./desk-api";
import { sourceOffset } from "./prior-exchanges";

const t = {
  title: "Review for knowledge",
  help: "Highlight a passage from this unverified reply. Save the proposed change for separate review. Nothing enters knowledge until approval.",
  source: "Response passage",
  use: "Use selection",
  invalid: "Select a nonblank passage first.",
  statement: "Proposed statement",
  kind: "Add as",
  proposal: "Proposal",
  question: "Open question",
  submit: "Save for review",
  cancel: "Cancel",
  approve: "Approve addition",
  reject: "Reject",
  pending: "Pending review",
  approved: "Approved",
  rejected: "Rejected",
  scope:
    "Approval adds this excerpt to the local inbox and one new knowledge item. Existing packs stay unchanged. Close to postpone a saved review.",
  stale: "Already decided elsewhere. Reopen the desk to see the result.",
  error:
    "Save unconfirmed. Retry unchanged or reopen the desk to check history.",
  revision: "Knowledge revision",
};
type Props = {
  answer: Answer;
  request: string;
  activity: string;
  version: number;
  date: (time: string) => string;
  busy: (state: boolean) => void;
  saved: (r: SavedReview) => void;
};

export function ResponseReview({
  answer,
  request,
  activity,
  version,
  date,
  busy,
  saved,
}: Props) {
  const field = useRef<HTMLTextAreaElement>(null);
  const [draft, setDraft] = useState<Suggestion>();
  const [error, setError] = useState("");
  const reviews = answer.reviews ?? [];
  function choose() {
    const input = field.current!;
    const start = sourceOffset(answer.text, input.selectionStart);
    const end = sourceOffset(answer.text, input.selectionEnd);
    const statement = Array.from(answer.text).slice(start, end).join("");
    if (!statement.trim()) {
      setError(t.invalid);
      return;
    }
    setError("");
    setDraft({
      id: crypto.randomUUID(),
      start,
      end,
      statement,
      kind: "proposal",
    });
  }
  async function save(path: string, body: object) {
    busy(true);
    setError("");
    try {
      const result: SavedReview = await local("/api/ai-desk/" + path, body);
      saved(result);
      if (draft?.id === result.id) setDraft(undefined);
    } catch (e) {
      setError(e instanceof Error && e.message === "409" ? t.stale : t.error);
    } finally {
      busy(false);
    }
  }
  return (
    <details className="response-review">
      <summary>
        {t.title} ({reviews.length})
      </summary>
      <h3>
        <bdi>{activity}</bdi> · v{version}
      </h3>
      <small>{t.help}</small>
      {!draft ? (
        <>
          <label>
            {t.source}
            <textarea ref={field} readOnly dir="auto" value={answer.text} />
          </label>
          <button onClick={choose}>{t.use}</button>
        </>
      ) : (
        <>
          <blockquote dir="auto">
            {Array.from(answer.text).slice(draft.start, draft.end).join("")}
          </blockquote>
          <label>
            {t.kind}
            <select
              aria-label={t.kind}
              value={draft.kind}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  id: crypto.randomUUID(),
                  kind: e.target.value as Suggestion["kind"],
                })
              }
            >
              <option value="proposal">{t.proposal}</option>
              <option value="question">{t.question}</option>
            </select>
          </label>
          <label>
            {t.statement}
            <textarea
              aria-label={t.statement}
              dir="auto"
              value={draft.statement}
              onChange={(e) =>
                setDraft({
                  ...draft,
                  id: crypto.randomUUID(),
                  statement: e.target.value,
                })
              }
            />
          </label>
          <section className="actions">
            <button
              disabled={
                !draft.statement.trim() ||
                Array.from(draft.statement).length > 50000
              }
              onClick={() =>
                save(request + "/responses/" + answer.id + "/reviews", draft)
              }
            >
              {t.submit}
            </button>
            <button
              onClick={() => {
                setDraft(undefined);
                setError("");
              }}
            >
              {t.cancel}
            </button>
          </section>
        </>
      )}
      {error && <aside role="alert">{error}</aside>}
      {reviews.map((r) => (
        <section key={r.id} className="review-item">
          <strong>
            {t[r.decision ?? "pending"]} · {t[r.kind]}
          </strong>
          <time>{date(r.decided ?? r.created)}</time>
          <blockquote dir="auto">
            {Array.from(answer.text).slice(r.start, r.end).join("")}
          </blockquote>
          <p dir="auto">{r.statement}</p>
          {r.revision && (
            <small>
              {t.revision} #{r.revision}
            </small>
          )}
          {!r.decision && (
            <>
              <small>{t.scope}</small>
              <section className="actions">
                {(["approved", "rejected"] as const).map((decision) => (
                  <button
                    key={decision}
                    className={decision === "approved" ? "save" : ""}
                    onClick={() =>
                      save("reviews/" + r.id, { decision, confirmed: true })
                    }
                  >
                    {decision === "approved" ? t.approve : t.reject}
                  </button>
                ))}
              </section>
            </>
          )}
        </section>
      ))}
    </details>
  );
}
