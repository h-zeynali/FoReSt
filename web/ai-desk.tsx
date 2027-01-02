import { useEffect, useRef, useState } from "react";
import "./ai-desk.css";
import { ContextReview } from "./context-review";
import { EntityPackDiscovery } from "./entity-pack-discovery";
import { ResponseReview } from "./response-review";
import {
  local,
  type Pack,
  type Item,
  type Draft,
  type Entry,
  type Answer,
} from "./desk-api";

const t = {
  title: "AI Request Desk",
  select: "Select context",
  edit: "Edit as new request",
  whole: "Whole pack",
  origins: "Excerpt sources (local only)",
  original: "Open original request",
  response: "Response",
  frozen: "Reviewed selection",
  close: "Close",
  loading: "Loading…",
  failed: "Could not load history. Close and reopen the desk to retry.",
  empty: "Approve a saved version in Knowledge & context first.",
  history: "Request history",
  fresh: "New manual request",
  pack: "Saved pack",
  prompt: "Prompt",
  suggestion: "What should I check next? Cite the relevant revisions.",
  provider: "Provider (optional)",
  model: "Model (optional)",
  unknown: "Unknown",
  preview: "Material to copy",
  approve: "Approve and save locally",
  manual: "Manual · FoReSt sends nothing. Copying is a separate step.",
  approved: "Approved locally",
  copy: "Copy reviewed material",
  copied: "Copied. Submission is up to you.",
  denied: "Clipboard unavailable. Select and copy the reviewed material above.",
  error: "Save unconfirmed. Check the server and retry without editing.",
  long: "Use up to 50,000 characters.",
  reply: "Paste response",
  save: "Save response",
  saved: "Response saved locally.",
  responses: "Responses",
  version: "Version",
  purpose: "Activity recovery",
  capture: "Capture",
  revision: "Revision",
};

const base = "/api/ai-desk";

export function AiDesk({
  onKnowledge,
  format = new Intl.DateTimeFormat("en"),
}: {
  onKnowledge: () => void;
  format?: Intl.DateTimeFormat;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        onClick={() => {
          setOpen(true);
          dialog.current?.showModal();
        }}
      >
        {t.title}
      </button>
      <dialog
        className="ai-desk"
        ref={dialog}
        aria-label={t.title}
        onClose={() => setOpen(false)}
      >
        <div className="ai-heading">
          <h2>{t.title}</h2>
          <button onClick={() => dialog.current?.close()}>{t.close}</button>
        </div>
        {open && <Workspace format={format} onKnowledge={onKnowledge} />}
      </dialog>
    </>
  );
}

function Workspace({
  format,
  onKnowledge,
}: {
  format: Intl.DateTimeFormat;
  onKnowledge: () => void;
}) {
  const [data, setData] = useState<{ packs: Pack[]; items: Item[] }>();
  const [history, setHistory] = useState<Entry[]>([]);
  const [draft, setDraft] = useState<Draft>({
    id: "",
    pack: 0,
    prompt: t.suggestion,
    provider: null,
    model: null,
  });
  const [selected, select] = useState("");
  const [selecting, setSelecting] = useState(false);
  const [discovery, setDiscovery] = useState<{
    pack: number;
    entity: string;
  }>();
  const [replies, setReplies] = useState<
    Record<string, { id: string; text: string }>
  >({});
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("");
  useEffect(() => {
    async function load() {
      try {
        const requests = await local(base);
        const context = await local("/api/context");
        setHistory(requests);
        setData(context);
      } catch {
        setStatus(t.failed);
      }
    }
    void load();
  }, []);
  if (!data) return <p role="status">{status || t.loading}</p>;
  if (!data.packs.length) return <p className="empty">{t.empty}</p>;
  const entry = history.find((x) => x.id === selected);
  const excerpts = entry?.assembly?.manifest.options.exchanges ?? [];
  const current = entry ?? draft;
  const packs = new Map(data.packs.map((p) => [p.id, p]));
  const pack = packs.get(discovery?.pack ?? current.pack);
  const reply = replies[selected];
  const long =
    Array.from(entry ? (reply?.text ?? "") : draft.prompt).length > 50000;
  const byRev = new Map(data.items.map((x) => [x.rev, x]));
  const name = (p: Pack) => p.activity + " · " + t.version + " " + p.version;
  const date = (value: string) => format.format(new Date(value));
  const material =
    entry?.assembly?.material ??
    (pack
      ? [
          t.purpose + " · " + name(pack),
          ...pack.revisions.map((rev) => {
            const item = byRev.get(rev)!;
            return `${item.kind} · ${t.revision} ${rev} · ${t.capture} ${item.source}\n${item.text}`;
          }),
          t.prompt + "\n" + current.prompt,
        ].join("\n\n")
      : "");
  function edit(change: Partial<Draft>) {
    setDraft({ ...draft, ...change, id: crypto.randomUUID() });
    setStatus("");
  }
  async function save() {
    setBusy(true);
    setStatus("");
    try {
      if (entry) {
        const answer: Answer = await local(
          base + "/" + entry.id + "/responses",
          reply,
        );
        setHistory(
          history.map((x) =>
            x.id === entry.id
              ? { ...x, responses: [...x.responses, answer] }
              : x,
          ),
        );
        setReplies({ ...replies, [entry.id]: { id: "", text: "" } });
        setStatus(t.saved);
      } else {
        const saved = await local(base, { ...draft, approved: true });
        setHistory([{ ...saved, responses: [] }, ...history]);
        select(saved.id);
        edit({});
      }
    } catch {
      setStatus(t.error);
    } finally {
      setBusy(false);
    }
  }
  async function copy() {
    setBusy(true);
    try {
      await navigator.clipboard.writeText(material);
      setStatus(t.copied);
    } catch {
      setStatus(t.denied);
    } finally {
      setBusy(false);
    }
  }
  async function reviewDiscovered(packId: number, entity: string) {
    setBusy(true);
    try {
      const [context, requests] = await Promise.all([
        local("/api/context"),
        local(base),
      ]);
      const refreshed: { packs: Pack[]; items: Item[] } = context;
      const available = new Set(refreshed.packs.map((p) => p.id));
      if (!available.has(packId)) throw Error("pack unavailable");
      setData(refreshed);
      setHistory(
        (requests as Entry[]).filter((request) => available.has(request.pack)),
      );
      select("");
      setDiscovery({ pack: packId, entity });
      setSelecting(true);
    } finally {
      setBusy(false);
    }
  }
  if (selecting && pack) {
    return (
      <ContextReview
        pack={pack}
        versions={data.packs}
        history={history.filter(
          (x) => packs.get(x.pack)?.activity === pack.activity,
        )}
        items={byRev}
        initial={
          entry
            ? {
                id: entry.id,
                pack: entry.pack,
                prompt: entry.prompt,
                provider: entry.provider,
                model: entry.model,
              }
            : { ...draft, pack: pack.id }
        }
        initialEntity={discovery?.entity}
        previous={entry?.assembly}
        format={format}
        cancel={() => {
          setDiscovery(undefined);
          setSelecting(false);
        }}
        saved={(record) => {
          setHistory([record, ...history]);
          select(record.id);
          setDiscovery(undefined);
          setSelecting(false);
          edit({});
        }}
      />
    );
  }
  return (
    <fieldset className="core" disabled={busy}>
      <p>{t.manual}</p>
      <label>
        {t.history}
        <select
          value={selected}
          onChange={(e) => {
            select(e.target.value);
            setStatus("");
          }}
        >
          <option value="">{t.fresh}</option>
          {history.map((x) => (
            <option key={x.id} value={x.id}>
              {x.id.slice(0, 8)} · {name(packs.get(x.pack)!)} ·{" "}
              {date(x.approved_at)}
            </option>
          ))}
        </select>
      </label>
      {entry ? (
        <>
          <strong>
            {t.approved} · {date(entry.approved_at)}
          </strong>
          <code dir="ltr">{entry.id}</code>
          <p>
            {t.provider} · <bdi>{entry.provider || t.unknown}</bdi> · {t.model}{" "}
            · <bdi>{entry.model || t.unknown}</bdi>
          </p>
        </>
      ) : (
        <>
          <EntityPackDiscovery format={format} choose={reviewDiscovered} />
          <label>
            {t.pack}
            <select
              dir="auto"
              value={draft.pack}
              onChange={(e) => edit({ pack: Number(e.target.value) })}
            >
              <option value={0} disabled>
                —
              </option>
              {data.packs.map((p) => (
                <option key={p.id} value={p.id}>
                  {name(p)} · {date(p.created_at)}
                </option>
              ))}
            </select>
          </label>
        </>
      )}
      {pack && (
        <>
          {!entry ? (
            <button className="link" onClick={() => setSelecting(true)}>
              {t.select}
            </button>
          ) : (
            <p>{entry.assembly ? t.frozen : t.whole}</p>
          )}
          {excerpts.length > 0 && (
            <details key={entry?.id}>
              <summary>{t.origins}</summary>
              {excerpts.map((part, i) => {
                const original = history.find((r) => r.id === part.request_id);
                const index = original?.responses.findIndex(
                  (a) => a.id === part.response_id,
                );
                return (
                  <article key={i}>
                    <bdi>
                      H{i + 1} ·{" "}
                      {part.response_id
                        ? t.response +
                          " " +
                          (index != null && index >= 0 ? index + 1 : t.unknown)
                        : t.prompt}{" "}
                      · {part.request_id.slice(0, 8)}
                    </bdi>
                    <button
                      disabled={!original}
                      onClick={() => {
                        select(part.request_id);
                        setStatus("");
                      }}
                    >
                      {t.original} H{i + 1}
                    </button>
                  </article>
                );
              })}
            </details>
          )}
          <h3>{t.preview}</h3>
          <pre dir="auto" tabIndex={0}>
            {material}
          </pre>
          {!entry ? (
            <>
              <label>
                {t.prompt}
                <textarea
                  dir="auto"
                  value={draft.prompt}
                  onChange={(e) => edit({ prompt: e.target.value })}
                />
              </label>
              <div className="selectors">
                {(["provider", "model"] as const).map((key) => (
                  <label key={key}>
                    {t[key]}
                    <input
                      dir="auto"
                      maxLength={120}
                      value={draft[key] ?? ""}
                      onChange={(e) => edit({ [key]: e.target.value || null })}
                    />
                  </label>
                ))}
              </div>
              <button
                className="save"
                disabled={long || !draft.prompt.trim()}
                onClick={save}
              >
                {t.approve}
              </button>
            </>
          ) : (
            <>
              <button className="save" onClick={copy}>
                {t.copy}
              </button>
              <button
                onClick={() => {
                  if (entry.assembly) {
                    setSelecting(true);
                    return;
                  }
                  setDraft({
                    id: crypto.randomUUID(),
                    pack: entry.pack,
                    prompt: entry.prompt,
                    provider: entry.provider,
                    model: entry.model,
                  });
                  select("");
                  setStatus("");
                }}
              >
                {t.edit}
              </button>
              <h3>
                {t.responses} · {entry.responses.length}
              </h3>
              {entry.responses.map((answer) => (
                <article key={answer.id}>
                  <time dateTime={answer.received_at}>
                    {date(answer.received_at)}
                  </time>
                  <p dir="auto">{answer.text}</p>
                  {entry.assembly?.manifest.options.extra_packs?.length ? (
                    <p>
                      Replies to multi-pack requests stay in request history.
                    </p>
                  ) : (
                    <ResponseReview
                      request={entry.id}
                      answer={answer}
                      activity={pack.activity}
                      version={pack.version}
                      date={date}
                      busy={setBusy}
                      saved={(review) => {
                        setHistory((old) =>
                          old.map((x) =>
                            x.id !== entry.id
                              ? x
                              : {
                                  ...x,
                                  responses: x.responses.map((a) =>
                                    a.id !== answer.id
                                      ? a
                                      : {
                                          ...a,
                                          reviews: [
                                            ...(a.reviews ?? []).filter(
                                              (r) => r.id !== review.id,
                                            ),
                                            review,
                                          ],
                                        },
                                  ),
                                },
                          ),
                        );
                        if (review.decision === "approved") onKnowledge();
                      }}
                    />
                  )}
                </article>
              ))}
              <label>
                {t.reply} · <bdi>{entry.id.slice(0, 8)}</bdi>
                <textarea
                  dir="auto"
                  value={reply?.text ?? ""}
                  onChange={(e) => {
                    setReplies({
                      ...replies,
                      [selected]: {
                        id: crypto.randomUUID(),
                        text: e.target.value,
                      },
                    });
                    setStatus("");
                  }}
                />
              </label>
              <button
                className="save"
                disabled={long || !reply?.text.trim()}
                onClick={save}
              >
                {t.save}
              </button>
            </>
          )}
        </>
      )}
      <p role="status">{long ? t.long : status}</p>
    </fieldset>
  );
}
