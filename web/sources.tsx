import { useEffect, useState } from "react";
import "./sources.css";

export const words = {
  title: "Sources",
  name: "Source name",
  root: "Absolute folder path",
  kind: "Source type",
  folder: "Markdown folder",
  obsidian: "Obsidian vault",
  recursive: "Include subfolders",
  register: "Register folder",
  intro:
    "Read-only access. Registration saves the path locally without scanning it.",
  none: "No scans yet",
  propose: "Review scan",
  scope: "This folder only",
  tree: "Includes subfolders",
  proposal:
    "Detect changes by reading and hashing visible .md files up to 512 KiB each. Store paths, sizes, timestamps and fingerprints locally. No text imports, knowledge edits or external calls. Large folders may take time.",
  manual:
    "Check the listed folder in your file manager. No checkpoint is updated. Review a new scan when ready.",
  approve: "Approve scan",
  reject: "Reject",
  postpone: "Postpone",
  manualAction: "Perform manually",
  cancel: "Cancel",
  history: "Activity log",
  blocked: "Skipped or inaccessible paths",
  preview: "Read note",
  lines: "Select lines to import",
  first: "First line",
  last: "Last line",
  save: "Approve excerpt",
  help: "Recheck this file and copy only the lines shown below into the local inbox. The original stays unchanged. Knowledge requires separate confirmation.",
  done: "Excerpt available in Quick capture. Choose Add knowledge there to review it.",
  related: "Linked captures to review",
  move: "Possible move",
  stale: "Source or file changed. Review a fresh scan.",
  invalid:
    "Check the absolute path, file access, UTF-8 encoding and selected lines (1–50,000 characters).",
  error: "Cannot verify this operation. Reload and check the activity log.",
  loading: "Loading…",
  new: "New",
  changed: "Changed",
  unchanged: "Unchanged",
  missing: "Missing",
  unavailable: "Unavailable",
  complete: "Scan complete",
  partial: "Partial scan",
  failed: "Scan failed. Previous checkpoint retained.",
  registered: "Registered",
  import: "Excerpt saved",
  previous: "Last scan with results",
  lastCheck: "Last successful file check",
  busy: "Working…",
  empty: "No Markdown files found.",
  close: "Close preview",
};
const t = words;
const events = {
  reject: "Rejected",
  postpone: "Postponed",
  manual: "Manual review",
  complete: t.complete,
  partial: t.partial,
  failed: t.failed,
  registered: t.registered,
  import: t.import,
  preview: t.preview,
};
type FileInfo = {
  digest?: string;
  size?: number;
  checked?: string;
  possible?: string[];
  status: "new" | "changed" | "missing" | "unavailable" | "unchanged";
};
type Registry = {
  id: string;
  name: string;
  root: string;
  recursive: boolean;
  kind: "folder" | "obsidian";
  generation: number;
  scanned?: string;
  blocked: string[];
  files: Record<string, FileInfo>;
  history: { event: keyof typeof events; time: string; detail?: string }[];
};
async function request(path: string, body?: object) {
  const response = await fetch("/api/sources" + path, {
    headers: { "X-Forest": "1", "Content-Type": "application/json" },
    method: body ? "POST" : "GET",
    body: JSON.stringify(body),
  });
  if (!response.ok) throw response.status;
  return response.json();
}
export function Sources({
  format,
  refresh,
  captures,
}: {
  format: Intl.DateTimeFormat;
  refresh: () => Promise<void>;
  captures: { origin: string }[];
}) {
  const [list, setList] = useState<Registry[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [proposal, setProposal] = useState("");
  const [preview, setPreview] = useState<{
    id: string;
    path: string;
    digest: string;
    lines: string[];
  } | null>(null);
  const [first, start] = useState(1),
    [last, end] = useState(1);
  const date = (time: string) => format.format(new Date(time));
  const selected =
    preview && first >= 1 && last >= first && last <= preview.lines.length
      ? preview.lines.slice(first - 1, last).join("")
      : "";
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError("");
    setNote("");
    try {
      await action();
    } catch (e) {
      setError(e === 409 ? t.stale : e === 422 ? t.invalid : t.error);
    } finally {
      setBusy(false);
    }
  }
  async function load() {
    setList(await request(""));
  }
  useEffect(() => {
    void run(load);
  }, []);
  function clear() {
    setPreview(null);
    setProposal("");
    setNote("");
    setError("");
  }
  return (
    <fieldset className="core sources" disabled={busy}>
      <h1>{t.title}</h1>
      <p>
        <bdi>{t.intro}</bdi>
      </p>
      <form
        className="box"
        onSubmit={(e) => {
          e.preventDefault();
          const form = e.currentTarget;
          const data = new FormData(form);
          clear();
          void run(async () => {
            await request("", {
              ...Object.fromEntries(data),
              recursive: data.has("recursive"),
            });
            form.reset();
            await load();
          });
        }}
      >
        <div className="selectors">
          <label>
            {t.name}
            <input name="name" required maxLength={100} dir="auto" />
          </label>
          <label>
            {t.kind}
            <select name="kind">
              <option value="folder">{t.folder}</option>
              <option value="obsidian">{t.obsidian}</option>
            </select>
          </label>
        </div>
        <label>
          {t.root}
          <input name="root" required dir="ltr" maxLength={2048} />
        </label>
        <div className="actions">
          <label className="toggle">
            <input type="checkbox" name="recursive" />
            {t.recursive}
          </label>
          <button className="save">{t.register}</button>
        </div>
      </form>
      <div className="notice" dir="auto" role="status">
        {busy ? t.busy : error || note}
      </div>
      {list.map((s) => {
        const log = s.history.at(-1)!;
        const entries = Object.entries(s.files).sort(([a], [b]) =>
          a.localeCompare(b),
        );
        return (
          <article key={s.id}>
            <div>
              <b dir="auto">{s.name}</b>
              <span>
                {t[s.kind]} · {s.recursive ? t.tree : t.scope}
              </span>
            </div>
            <code dir="ltr">{s.root}</code>
            <p>
              {events[log.event]} · {date(log.time)}
            </p>
            <small>
              {s.scanned ? t.previous + " · " + date(s.scanned) : t.none}
            </small>
            {log.event === "manual" && <p dir="auto">{t.manual}</p>}
            <div className="actions">
              <button
                onClick={() => {
                  clear();
                  setProposal(s.id);
                }}
              >
                {t.propose}
              </button>
              <details>
                <summary>{t.history}</summary>
                {s.history
                  .slice()
                  .reverse()
                  .map((h, i) => (
                    <p key={i}>
                      {events[h.event]} · {date(h.time)} <bdi>{h.detail}</bdi>
                    </p>
                  ))}
              </details>
            </div>
            {proposal === s.id && (
              <section className="proposal">
                <p dir="auto">{t.proposal}</p>
                <div className="actions">
                  {(["approve", "reject", "postpone", "manual"] as const).map(
                    (decision) => (
                      <button
                        key={decision}
                        className={decision === "approve" ? "save" : ""}
                        onClick={() =>
                          run(async () => {
                            await request("/" + s.id + "/scan", {
                              decision,
                              generation: s.generation,
                            });
                            clear();
                            await load();
                          })
                        }
                      >
                        {decision === "manual" ? t.manualAction : t[decision]}
                      </button>
                    ),
                  )}
                </div>
              </section>
            )}
            {s.blocked.length > 0 && (
              <details>
                <summary>
                  {t.blocked} ({s.blocked.length})
                </summary>
                {s.blocked.map((p) => (
                  <p dir="auto" key={p}>
                    {p}
                  </p>
                ))}
              </details>
            )}
            {s.scanned && !entries.length && <p>{t.empty}</p>}
            {entries.map(([path, f]) => {
              const opened = preview?.id === s.id && preview.path === path;
              const related = captures.filter((c) =>
                c.origin.startsWith(
                  s.name + " [" + s.id + "] / " + path + " · L",
                ),
              );
              return (
                <section className="file" key={path}>
                  <div>
                    <bdi>{path}</bdi>
                    <mark>{t[f.status]}</mark>
                  </div>
                  {f.checked && (
                    <time>
                      {t.lastCheck} · {date(f.checked)} · {f.size} B
                    </time>
                  )}
                  {related.length > 0 && (
                    <p>
                      {t.related}: {related.length}
                    </p>
                  )}
                  {f.possible?.map((p) => (
                    <p key={p}>
                      {t.move}: <bdi>{p}</bdi>
                    </p>
                  ))}
                  {f.digest &&
                    !["unavailable", "missing"].includes(f.status) && (
                      <button
                        onClick={() => {
                          clear();
                          if (!opened)
                            void run(async () => {
                              const lines: string[] = await request(
                                "/" + s.id + "/preview",
                                { path, digest: f.digest, approved: true },
                              );
                              await load();
                              setPreview({
                                id: s.id,
                                path,
                                digest: f.digest!,
                                lines,
                              });
                              start(1);
                              end(1);
                            });
                        }}
                      >
                        {opened ? t.close : t.preview}
                      </button>
                    )}
                  {opened && (
                    <section>
                      <ol>
                        {preview.lines.map((l, i) => (
                          <li key={i} dir="auto">
                            {l}
                          </li>
                        ))}
                      </ol>
                      <h3>{t.lines}</h3>
                      <div className="selectors">
                        {(
                          [
                            [t.first, first, start],
                            [t.last, last, end],
                          ] as const
                        ).map(([label, value, update]) => (
                          <label key={String(label)}>
                            {String(label)}
                            <input
                              type="number"
                              min={1}
                              max={preview.lines.length}
                              value={Number(value) || ""}
                              onChange={(e) =>
                                typeof update === "function" &&
                                update(Number(e.target.value))
                              }
                            />
                          </label>
                        ))}
                      </div>
                      <p dir="auto">{t.help}</p>
                      <blockquote dir="auto">{selected}</blockquote>
                      <button
                        className="save"
                        disabled={
                          !selected.trim() ||
                          Array.from(selected).length > 50000
                        }
                        onClick={() =>
                          run(async () => {
                            await request("/" + s.id + "/import", {
                              path,
                              digest: preview.digest,
                              first,
                              last,
                              approved: true,
                            });
                            clear();
                            await refresh();
                            await load();
                            setNote(t.done);
                          })
                        }
                      >
                        {t.save}
                      </button>
                    </section>
                  )}
                </section>
              );
            })}
          </article>
        );
      })}
    </fieldset>
  );
}
