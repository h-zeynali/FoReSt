import { useRef, useState } from "react";
import type { Entry, ExchangeExcerpt, Pack } from "./desk-api";

const t = {
  title: "Earlier exchanges",
  reset: "Previous excerpts were cleared. Select them again to reuse them.",
  empty: "No saved requests for this activity.",
  warning:
    "Highlight only text you want to share. Approved excerpts stay in local history in plain text. Check the destination account before pasting.",
  request: "Earlier request",
  source: "Quote from",
  choose: "Choose…",
  prompt: "Prior prompt",
  reply: "Unverified AI response",
  text: "Source text",
  add: "Add selected text",
  remove: "Remove excerpt",
  invalid: "Select a nonblank passage that has not already been added.",
};

// Textareas count UTF-16 units with LF newlines. The API counts original code points.
export function sourceOffset(text: string, position: number) {
  let units = 0;
  let points = 0;
  for (const [chunk] of text.matchAll(/\r\n|./gsu)) {
    if (units >= position) break;
    units += chunk === "\r\n" ? 1 : chunk.length;
    points += chunk === "\r\n" ? 2 : 1;
  }
  return points;
}

type Props = {
  history: Entry[];
  versions: Pack[];
  date: (value: string) => string;
  reset: boolean;
  selected: ExchangeExcerpt[];
  onChange: (selection: ExchangeExcerpt[]) => void;
};

export function PriorExchanges({
  history,
  versions,
  date,
  reset,
  selected,
  onChange,
}: Props) {
  const [request, setRequest] = useState("");
  const [source, setSource] = useState("");
  const [error, setError] = useState(false);
  const field = useRef<HTMLTextAreaElement>(null);
  const entry = history.find((r) => r.id === request);
  const text =
    source === "prompt"
      ? entry?.prompt
      : entry?.responses.find((a) => a.id === source)?.text;

  function add() {
    const el = field.current;
    if (!el || !text) return;
    const start = sourceOffset(text, el.selectionStart);
    const end = sourceOffset(text, el.selectionEnd);
    const reply = source === "prompt" ? null : source;
    if (
      !el.value.slice(el.selectionStart, el.selectionEnd).trim() ||
      selected.some(
        (s) =>
          s.request_id === request &&
          s.response_id === reply &&
          s.start === start &&
          s.end === end,
      )
    ) {
      setError(true);
      return;
    }
    setError(false);
    onChange([
      ...selected,
      { request_id: request, response_id: reply, start, end },
    ]);
  }

  return (
    <>
      {reset && !selected.length && <p>{t.reset}</p>}
      <details>
        <summary>
          {t.title} · {selected.length} / 100
        </summary>
        {!history.length ? (
          <p>{t.empty}</p>
        ) : (
          <>
            <p>{t.warning}</p>
            <label>
              {t.request}
              <select
                value={request}
                onChange={(e) => {
                  setRequest(e.target.value);
                  setSource("");
                  setError(false);
                }}
              >
                <option value="">{t.choose}</option>
                {history.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.id.slice(0, 8)} · v
                    {versions.find((p) => p.id === r.pack)?.version} ·{" "}
                    {date(r.approved_at)}
                  </option>
                ))}
              </select>
            </label>
            {entry && (
              <label>
                {t.source}
                <select
                  value={source}
                  onChange={(e) => {
                    setSource(e.target.value);
                    setError(false);
                  }}
                >
                  <option value="">{t.choose}</option>
                  <option value="prompt">{t.prompt}</option>
                  {entry.responses.map((a, i) => (
                    <option key={a.id} value={a.id}>
                      {t.reply} {i + 1} · {date(a.received_at)}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {text && (
              <>
                <label>
                  {t.text}
                  <textarea
                    key={source}
                    ref={field}
                    readOnly
                    dir="auto"
                    rows={6}
                    value={text}
                  />
                </label>
                <button disabled={selected.length >= 100} onClick={add}>
                  {t.add}
                </button>
                {error && <p role="alert">{t.invalid}</p>}
              </>
            )}
            {selected.map((part, i) => {
              const r = history.find((h) => h.id === part.request_id)!;
              const answer = r.responses.find((a) => a.id === part.response_id);
              return (
                <article key={i}>
                  <strong>
                    H{i + 1} · {answer ? t.reply : t.prompt} ·{" "}
                    {r.id.slice(0, 8)} ·{" "}
                    {date(answer?.received_at ?? r.approved_at)}
                  </strong>
                  <p dir="auto">
                    {Array.from(answer?.text ?? r.prompt)
                      .slice(part.start, part.end)
                      .join("")}
                  </p>
                  <button
                    onClick={() => {
                      setError(false);
                      onChange(selected.filter((s) => s !== part));
                    }}
                  >
                    {t.remove} H{i + 1}
                  </button>
                </article>
              );
            })}
          </>
        )}
      </details>
    </>
  );
}
