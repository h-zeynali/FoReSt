import { useEffect, useState } from "react";
import { DocumentSearch, type DocumentResults } from "./document-search";
import "./sources.css";

const actions = {
  edit: "Edit source",
  disable: "Disable",
  enable: "Enable",
  archive: "Archive source",
  restore: "Restore disabled",
  move: "Confirm move",
};
const impact = {
  edit: "Changing the folder, subfolder scope or selected formats requires a fresh approved scan.",
  disable: "Block scans, previews and imports. Keep the last checkpoint.",
  enable:
    "Allow scan proposals again. Approve a fresh scan before reading files.",
  archive:
    "Retire this registration and block access. You can restore it later.",
  restore:
    "Return this registration to the disabled list. Enable it separately.",
  move: "Check the old path is absent and read the destination to verify its fingerprint. Link both capture histories only if this is the same note.",
};
type Action = keyof typeof actions;
export const isAiExcerpt = (origin: string) =>
  origin.startsWith("Unverified AI response ") &&
  origin.includes(" · Review ") &&
  !origin.includes(" · L");
export const words = {
  evidenceLabel: (origin: string) =>
    isAiExcerpt(origin) ? "Saved AI excerpt · unverified" : words.historical,
  active: "Active",
  disabled: "Disabled",
  archived: "Archived",
  snapshot:
    "Historical results only. File access requires an active source and a fresh scan.",
  keep: "Original files and saved excerpts stay unchanged.",
  apply: "Approve change",
  historical: "Saved excerpt · live file availability unverified",
  title: "Sources",
  name: "Source name",
  root: "Absolute folder path",
  kind: "Source type",
  folder: "Local folder",
  formats: "File formats",
  formatsRequired: "Select at least one file format.",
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
    "Detect changes by reading and hashing visible files in the selected formats up to 512 KiB each. Store paths, sizes, timestamps and fingerprints locally. No text imports, knowledge edits or external calls. Large folders may take time.",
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
  empty: "No files found in the selected formats.",
  close: "Close preview",
};
const t = words;
const events = {
  edit: "Source edited",
  disable: "Disabled",
  enable: "Enabled",
  archive: "Archived",
  restore: "Restored disabled",
  move: "Move linked",
  reject: "Rejected",
  postpone: "Postponed",
  manual: "Manual review",
  complete: t.complete,
  partial: t.partial,
  failed: t.failed,
  registered: t.registered,
  import: t.import,
  preview: t.preview,
  search: "Approved text search",
};
type FileInfo = {
  origins: string[];
  digest?: string;
  size?: number;
  checked?: string;
  possible?: string[];
  status: "new" | "changed" | "missing" | "unavailable" | "unchanged";
};
type Registry = {
  state: "active" | "disabled" | "archived";
  needs_scan: boolean;
  id: string;
  name: string;
  root: string;
  recursive: boolean;
  kind: "folder" | "obsidian";
  formats: string[];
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
function FormatChoices({
  catalog,
  initial,
}: {
  catalog: Record<string, string>;
  initial: string[];
}) {
  return (
    <fieldset>
      <legend>{t.formats}</legend>
      {Object.entries(catalog).map(([key, label]) => (
        <label className="toggle" key={key}>
          <input
            type="checkbox"
            name="formats"
            value={key}
            defaultChecked={initial.includes(key)}
          />
          {label}
        </label>
      ))}
    </fieldset>
  );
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
  const [catalog, setCatalog] = useState<Record<string, string>>({});
  const [kind, setKind] = useState<Registry["kind"]>("folder");
  const [list, setList] = useState<Registry[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [proposal, setProposal] = useState("");
  const [change, setChange] = useState<{
    id: string;
    action: Action;
    previous?: string;
    target?: string;
  }>();
  const [preview, setPreview] = useState<{
    generation: number;
    id: string;
    path: string;
    digest: string;
    lines: string[];
    fromSearch?: boolean;
  } | null>(null);
  const [first, start] = useState(1),
    [last, end] = useState(1);
  const date = (time: string) => format.format(new Date(time));
  const selected =
    preview && first >= 1 && last >= first && last <= preview.lines.length
      ? preview.lines.slice(first - 1, last).join("")
      : "";
  async function run<T>(action: () => Promise<T>) {
    setBusy(true);
    setError("");
    setNote("");
    try {
      return await action();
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
    void run(async () => {
      setCatalog(await request("/formats"));
      await load();
    });
  }, []);
  useEffect(() => {
    if (preview?.fromSearch) {
      document
        .getElementById("matching-note-preview")
        ?.scrollIntoView({ block: "start" });
    }
  }, [preview]);

  function openNote(s: Registry, path: string, digest: string, line?: number) {
    clear();
    void run(async () => {
      const lines: string[] = await request("/" + s.id + "/preview", {
        path,
        digest,
        approved: true,
        generation: s.generation,
      });
      await load();
      setPreview({
        generation: s.generation,
        id: s.id,
        path,
        digest,
        lines,
        fromSearch: line !== undefined,
      });
      start(line ?? 1);
      end(line ?? 1);
    });
  }

  function clear() {
    setChange(undefined);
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
          const formats = kind === "obsidian" ? ["md"] : data.getAll("formats");
          if (!formats.length) {
            setError(t.formatsRequired);
            return;
          }
          void run(async () => {
            await request("", {
              ...Object.fromEntries(data),
              formats,
              recursive: data.has("recursive"),
            });
            form.reset();
            setKind("folder");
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
            <select
              name="kind"
              value={kind}
              onChange={(event) =>
                setKind(event.target.value as Registry["kind"])
              }
            >
              <option value="folder">{t.folder}</option>
              <option value="obsidian">{t.obsidian}</option>
            </select>
          </label>
        </div>
        <label>
          {t.root}
          <input name="root" required dir="ltr" maxLength={2048} />
        </label>
        {kind === "folder" ? (
          <FormatChoices catalog={catalog} initial={["md"]} />
        ) : (
          <p>
            {t.formats} · {catalog.md}
          </p>
        )}
        <div className="actions">
          <label className="toggle">
            <input type="checkbox" name="recursive" />
            {t.recursive}
          </label>
          <button className="save" disabled={!Object.keys(catalog).length}>
            {t.register}
          </button>
        </div>
      </form>
      <div className="notice" dir="auto" role="status">
        {busy ? t.busy : error || note}
      </div>
      {list.map((s) => {
        const active = s.state === "active";
        const readable = active && !s.needs_scan;
        function review(action: Action, previous?: string, target?: string) {
          clear();
          setChange({ id: s.id, action, previous, target });
        }
        function confirmation() {
          if (!change || change.id !== s.id) return null;
          const { action, previous, target } = change;
          return (
            <form
              className="proposal"
              key={action}
              onSubmit={(e) => {
                e.preventDefault();
                const data = new FormData(e.currentTarget);
                const settings =
                  action === "edit"
                    ? {
                        ...Object.fromEntries(data),
                        kind: s.kind,
                        formats:
                          s.kind === "obsidian"
                            ? ["md"]
                            : data.getAll("formats"),
                        recursive: data.has("recursive"),
                      }
                    : undefined;
                if (settings && !settings.formats.length) {
                  setError(t.formatsRequired);
                  return;
                }
                void run(async () => {
                  await request("/" + s.id + "/lifecycle", {
                    action,
                    previous,
                    target,
                    settings,
                    approved: true,
                    generation: s.generation,
                  });
                  clear();
                  await load();
                });
              }}
            >
              <h3>{actions[action]}</h3>
              {action === "edit" && (
                <>
                  <label>
                    {t.name}
                    <input
                      name="name"
                      required
                      maxLength={100}
                      dir="auto"
                      defaultValue={s.name}
                    />
                  </label>
                  <label>
                    {t.root}
                    <input
                      name="root"
                      required
                      maxLength={2048}
                      dir="ltr"
                      defaultValue={s.root}
                    />
                  </label>
                  <label className="toggle">
                    <input
                      type="checkbox"
                      name="recursive"
                      defaultChecked={s.recursive}
                    />
                    {t.recursive}
                  </label>
                  {s.kind === "folder" && (
                    <FormatChoices catalog={catalog} initial={s.formats} />
                  )}
                </>
              )}
              {target && (
                <p dir="ltr">
                  <bdi>{previous}</bdi> → <bdi>{target}</bdi>
                </p>
              )}
              <p dir="auto">
                {impact[action]} {t.keep}
              </p>
              <div className="actions">
                <button className="save">{t.apply}</button>
                <button type="button" onClick={clear}>
                  {t.cancel}
                </button>
              </div>
            </form>
          );
        }
        const log = s.history.at(-1)!;
        const entries = Object.entries(s.files)
          .filter(([path]) =>
            s.formats.some((key) => path.toLowerCase().endsWith("." + key)),
          )
          .sort(([a], [b]) => a.localeCompare(b));
        return (
          <article key={s.id}>
            <div>
              <b dir="auto">{s.name}</b>
              <span>
                {t[s.kind]} · {s.formats.map((key) => "." + key).join(", ")} ·{" "}
                {s.recursive ? t.tree : t.scope}
              </span>
            </div>
            <code dir="ltr">{s.root}</code>
            <mark>{t[s.state]}</mark>
            {!readable && <p dir="auto">{t.snapshot}</p>}
            <p>
              {events[log.event]} · {date(log.time)}
            </p>
            <small>
              {s.scanned ? t.previous + " · " + date(s.scanned) : t.none}
            </small>
            {log.event === "manual" && <p dir="auto">{t.manual}</p>}
            <div className="actions">
              {s.state === "archived" ? (
                <button onClick={() => review("restore")}>
                  {actions.restore}
                </button>
              ) : (
                <>
                  <button onClick={() => review("edit")}>{actions.edit}</button>
                  <button onClick={() => review(active ? "disable" : "enable")}>
                    {active ? actions.disable : actions.enable}
                  </button>
                  <button onClick={() => review("archive")}>
                    {actions.archive}
                  </button>
                </>
              )}
              {active && (
                <button
                  onClick={() => {
                    clear();
                    setProposal(s.id);
                  }}
                >
                  {t.propose}
                </button>
              )}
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
            {change?.action !== "move" && confirmation()}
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
            {readable && s.scanned && (
              <DocumentSearch
                key={s.id + ":" + s.generation}
                root={s.root}
                recursive={s.recursive}
                formats={s.formats}
                find={(query, path) => {
                  clear();
                  return run(async () => {
                    const result: DocumentResults = await request(
                      "/" + s.id + "/search",
                      {
                        generation: s.generation,
                        approved: true,
                        query,
                        path,
                      },
                    );
                    await load();
                    return result;
                  });
                }}
                open={(hit) => openNote(s, hit.path, hit.digest, hit.line)}
              />
            )}
            {s.scanned && !entries.length && <p>{t.empty}</p>}
            {entries.map(([path, f]) => {
              const opened = preview?.id === s.id && preview.path === path;
              const related = captures.filter((c) =>
                f.origins.some((prefix) =>
                  c.origin.startsWith(prefix + " · L"),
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
                  {readable &&
                    f.possible?.map((p) => (
                      <p key={p}>
                        {t.move}: <bdi>{p}</bdi>
                        <button onClick={() => review("move", path, p)}>
                          {actions.move}
                        </button>
                      </p>
                    ))}
                  {change?.previous === path && confirmation()}
                  {readable &&
                    f.digest &&
                    !["unavailable", "missing"].includes(f.status) && (
                      <button
                        onClick={() => {
                          if (opened) clear();
                          else openNote(s, path, f.digest!);
                        }}
                      >
                        {opened ? t.close : t.preview}
                      </button>
                    )}
                  {opened && (
                    <section
                      id={
                        preview.fromSearch ? "matching-note-preview" : undefined
                      }
                    >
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
                              generation: preview.generation,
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
