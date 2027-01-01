import { useEffect, useState } from "react";
import type { useProjects } from "./projects";
import "./scope.css";

export const projectId =
  new URLSearchParams(location.search).get("project") ?? "";
export const scopeHeaders = {
  "X-Forest": "1",
  "Content-Type": "application/json",
  ...(projectId ? { "X-Forest-Project": projectId } : {}),
};
const t = {
  title: "Activity scope",
  none: "Unassigned",
  change: "Change scope",
  reset: "Open unassigned",
  map: "Map existing activity",
  close: "Cancel",
  approve: "Confirm mapping",
  select: "Unassigned activity",
  empty: "No unassigned activity history.",
  missing: "Unknown project",
  hint: "Applies to knowledge, sessions, priorities and AI history. Inbox, sources and task lists remain shared.",
  confirm: "Changing scope reloads this tab. Save drafts first. Continue?",
  effect:
    "Link the entire activity history to this project, including earlier decisions and replies. The activity leaves Unassigned. This link cannot be undone here. Task labels and original records stay unchanged. Save any drafts before confirming. This tab will reload.",
  error:
    "Mapping unavailable. Check for an existing activity with this name or changed history. Reload and review again.",
  paused: "Pause this activity in Unassigned before mapping it.",
  review: "Review mapping",
  dest: "Destination",
  returnTo: "Return to active scope",
  active:
    "Active session in another scope. Pause it there before starting work here.",
  labels: {
    revisions: "Knowledge revisions",
    packs: "Saved packs",
    sessions: "Session entries",
    decisions: "Interruption records",
    requests: "AI requests",
    responses: "Replies",
    reviews: "Response reviews",
  },
};
type Counts = Record<keyof typeof t.labels, number>;
const path = "/api/activity-scope";

export function enter(id: string) {
  if (id === projectId || !window.confirm(t.confirm)) return;
  const url = new URL(location.href);
  if (id) url.searchParams.set("project", id);
  else url.searchParams.delete("project");
  location.assign(url);
}

export function ProjectScope({
  projects,
}: {
  projects: ReturnType<typeof useProjects>;
}) {
  const project = projects.latest.get(projectId);
  const [items, setItems] = useState<Record<string, Counts>>();
  const [activity, select] = useState("");
  const [error, warn] = useState("");
  const [busy, lock] = useState(false);
  const [review, setReview] = useState(false);
  const [active, setActive] = useState<string | null>(null);
  useEffect(() => {
    fetch(path + "/active", { headers: scopeHeaders })
      .then((r) => r.json())
      .then((data) => setActive(data.active ?? null))
      .catch(() => warn(t.error));
  }, []);
  async function map(save: boolean) {
    lock(true);
    warn("");
    try {
      const r = await fetch(path, {
        headers: scopeHeaders,
        method: save ? "POST" : "GET",
        body: save
          ? JSON.stringify({
              approved: true,
              activity,
              counts: items?.[activity],
              project_id: projectId,
              project_revision: project?.seq,
              project: project?.name,
            })
          : undefined,
      });
      const data = await r.json();
      if (!r.ok) {
        warn(data.detail === "pause_first" ? t.paused : t.error);
        return;
      }
      if (save) {
        location.reload();
        return;
      }
      setItems(data.activities);

      select(Object.keys(data.activities)[0] ?? "");
    } catch {
      warn(t.error);
    } finally {
      lock(false);
    }
  }
  return (
    <fieldset className="core scope" disabled={busy}>
      <div className="scope-row">
        <strong>
          {t.title} ·{" "}
          <bdi>{projectId ? (project?.name ?? t.missing) : t.none}</bdi>
        </strong>
        <button
          onClick={() =>
            projects.open({
              label: "",
              selected: projectId,
              pick: (p) => enter(p.project_id!),
            })
          }
        >
          {t.change}
        </button>
        {projectId && <button onClick={() => enter("")}>{t.reset}</button>}
        {project && !items && (
          <button onClick={() => map(false)}>{t.map}</button>
        )}
      </div>
      <small>{t.hint}</small>
      {active !== null && active !== projectId && (
        <p>
          {t.active}{" "}
          <button onClick={() => enter(active)}>
            {t.returnTo} ·{" "}
            <bdi>{active ? projects.latest.get(active)?.name : t.none}</bdi>
          </button>
        </p>
      )}
      {error && <p role="alert">{error}</p>}
      {items && project && (
        <section className="proposal">
          {!activity ? (
            <p>{t.empty}</p>
          ) : (
            <>
              <label>
                {t.select}
                <select
                  aria-label={t.select}
                  value={activity}
                  disabled={review}
                  onChange={(e) => select(e.target.value)}
                >
                  {Object.keys(items).map((name) => (
                    <option key={name}>{name}</option>
                  ))}
                </select>
              </label>
              {review && (
                <>
                  <strong>
                    {t.dest} · <bdi>{project.name}</bdi>
                  </strong>
                  <ul>
                    {Object.entries(items[activity]).map(([k, v]) => (
                      <li key={k}>
                        {t.labels[k as keyof Counts]} · {v}
                      </li>
                    ))}
                  </ul>
                  <p>{t.effect}</p>
                </>
              )}
              <button
                className="save"
                onClick={() => (review ? map(true) : setReview(true))}
              >
                {review ? t.approve : t.review}
              </button>
            </>
          )}
          <button
            onClick={() => {
              setItems(undefined);
              setReview(false);
              warn("");
            }}
          >
            {t.close}
          </button>
        </section>
      )}
    </fieldset>
  );
}
