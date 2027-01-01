import { useEffect, useRef, useState } from "react";
import type { Entry, Packet } from "./sessions";
import type { Row } from "./tasks";

const priorities = {
  unset: "Not set",
  low: "Low",
  normal: "Normal",
  high: "High",
};
const reasons = {
  blocked: "The incoming task is blocked. Check the blocker before switching.",
  higher: "The destination ranks higher under your activity priorities.",
  protect: "Your current activity ranks higher. Protect this work period.",
  commitment: "This commitment is due today or overdue.",
  due: "The incoming task is due today or overdue.",
  focus:
    "There is no immediate deadline or higher priority to justify breaking focus.",
};
const choices = {
  continue: "Continue current activity",
  later: "Schedule for later",
  switch: "Switch now",
  resume: "Resume saved session",
  priority: "Priority change",
};
const t = {
  title: "Interruption review",
  priority: "Confirmed priority",
  change: "Review priorities",
  reason: "Reason for change",
  level: "Activity priority",
  save: "Confirm priority",
  cancel: "Cancel",
  guidance:
    "Set priority for the current activity only. A task decision never changes it. Unset ranks alongside Normal.",
  select: "Incoming task",
  choose: "Choose an unfinished task",
  target: "Destination activity",
  preview: "Compare activities",
  none: "Start or resume an activity before comparing tasks.",
  keep: "You are working on",
  next: "Next action",
  suggest: "Recommendation",
  go: "Consider switching",
  stay: "Keep focus",
  deadline: "Due",
  unknown: "No deadline",
  commitment: "Commitment",
  cost: "Switching pauses this work and saves the current fields below. The task status and priorities will stay unchanged.",
  need: "Before switching, fill in Objective, Next action and Stopping point below.",
  date: "Review again on",
  later: "Save review date",
  manual:
    "This date is a local reminder in Sessions. No notification or automatic switch.",
  confirm: "Approve switch",
  stop: "Stopping point",
  start: "Start a fresh session with this task as objective and next action.",
  resume:
    "Reopen the previous packet instead, including its original next action.",
  history: "Interruption history",
  local: "Local user",
  failed:
    "Could not verify the operation. Retry unchanged or reload to check history.",
  stale:
    "This review is out of date. Copy unsaved edits, reload and compare again.",
  invalid: "Check the activity, stopping point, reason or future date.",
  saved: "Decision saved. The active session is unchanged.",
  pending: "Scheduled reviews",
  switching: "Save and pause",
  objective: "Current objective",
  return: "Return plan",
  savedNext: "Saved next action",
  empty: "No unfinished tasks to compare.",
  duplicate: "Choose a different destination activity.",
  prioritySaved:
    "Priority saved. Compare again to see the updated recommendation.",
};
type Priority = keyof typeof priorities;
type Preview = {
  activity: string;
  priority: Priority;
  target: string;
  target_priority: Priority;
  task: string;
  revision: number;
  title: string;
  day: string;
  due: string | null;
  commitment: boolean;
  reason: keyof typeof reasons;
  suggestion: "switch" | "continue";
};
type LogEntry = {
  seq: number;
  recorded: string;
  activity: string;
  priority: Priority;
} & (
  | { choice: "priority"; level: Priority; reason: string }
  | (Preview & {
      choice: "continue" | "later" | "switch" | "resume";
      revisit: string | null;
    })
);
export type SwitchProps = {
  tasks: Row[];
  switchTask: string;
  pickTask: (id: string) => void;
};
type Props = SwitchProps & {
  active?: Entry;
  entries: Entry[];
  draft: Packet;
  format: Intl.DateTimeFormat;
  lock: (busy: boolean) => void;
  switched: (rows: Entry[]) => void;
  request: (path: string, body?: object) => Promise<any>;
};
export function Interruptions({
  active,
  entries,
  draft,
  tasks,
  switchTask,
  pickTask,
  format,
  lock,
  switched,
  request,
}: Props) {
  const [events, setEvents] = useState<LogEntry[]>();
  const [note, setNote] = useState("");
  const [editing, edit] = useState(false);
  const [level, setLevel] = useState<Priority>("unset");
  const [reason, setReason] = useState("");
  const [destination, setDestination] = useState<{
    task: string;
    name: string;
  }>();
  const [result, setResult] = useState<Preview>();
  const [choice, choose] = useState<"switch" | "resume" | "later">();
  const [date, setDate] = useState("");
  const retry = useRef<{ text: string; id: string } | null>(null);
  useEffect(() => {
    request("interruptions")
      .then(setEvents)
      .catch(() => setNote(t.failed));
  }, [request]);
  const selected = tasks.find((r) => r.task === switchTask);
  const target =
    destination?.task === switchTask
      ? destination.name
      : (selected?.project ?? "");
  const preview =
    result &&
    result.task === selected?.task &&
    result.revision === selected.seq &&
    result.target === target.trim()
      ? result
      : undefined;
  const prior = entries.find(
    (e) => e.action === "pause" && e.activity === target.trim(),
  );
  const last = events?.find(
    (e) => e.choice === "priority" && e.activity === active?.activity,
  );
  const priority = last?.choice === "priority" ? last.level : "unset";
  const ready = !!(
    draft.next_action.trim() &&
    draft.objective.trim() &&
    draft.stopping.trim()
  );
  const day = (value: string) =>
    new Intl.DateTimeFormat(format.resolvedOptions().locale, {
      dateStyle: "medium",
      timeZone: "UTC",
    }).format(new Date(value));
  const pending = events?.filter(
    (e, i) =>
      e.choice === "later" &&
      tasks.some((r) => r.task === e.task) &&
      events.findIndex((x) => x.choice !== "priority" && x.task === e.task) ===
        i,
  );
  function reset() {
    setResult(undefined);
    choose(undefined);
    setNote("");
    setDate("");
  }
  async function send(action: keyof typeof choices | "preview") {
    if (!active || !events) return;
    const scope = { session: active.seq, previous: events[0]?.seq ?? 0 };
    const task = {
      ...scope,
      task: selected?.task,
      revision: selected?.seq,
      target: target.trim(),
    };
    lock(true);
    setNote("");
    try {
      if (action === "preview") {
        reset();
        setResult(await request("interruptions/preview", task));
        return;
      }
      const data =
        action === "priority"
          ? { ...scope, level, reason }
          : {
              ...task,
              day: preview?.day,
              revisit: action === "later" ? date : null,
              packet: action === "switch" || action === "resume" ? draft : null,
            };
      const body = { ...data, choice: action, approved: true };
      const text = JSON.stringify(body);
      if (retry.current?.text !== text)
        retry.current = { text, id: crypto.randomUUID() };
      const response = await request("interruptions", {
        ...body,
        id: retry.current.id,
      });
      setEvents(response.events);
      reset();
      edit(false);
      setReason("");
      if (action === "switch" || action === "resume") {
        pickTask("");
        switched(response.sessions);
      } else {
        setNote(action === "priority" ? t.prioritySaved : t.saved);
        if (action !== "priority") pickTask("");
      }
    } catch (e) {
      setNote(e === 409 ? t.stale : e === 422 ? t.invalid : t.failed);
    } finally {
      lock(false);
    }
  }
  if (!events) return note ? <p role="alert">{note}</p> : null;
  if (!active && !events.length && !switchTask) return null;
  return (
    <section className="interrupt">
      <h2>{t.title}</h2>
      {note && <p role="alert">{note}</p>}
      {!active ? (
        <p dir="auto">{t.none}</p>
      ) : (
        <>
          <section className="actions">
            <strong>
              {t.priority} · {priorities[priority]}
            </strong>
            <button
              onClick={() => {
                edit(!editing);
                setLevel(priority);
                reset();
              }}
            >
              {t.change}
            </button>
          </section>
          {editing ? (
            <section>
              <p dir="auto">{t.guidance}</p>
              <label>
                {t.level}
                <select
                  aria-label={t.level}
                  value={level}
                  onChange={(e) => setLevel(e.target.value as Priority)}
                >
                  {Object.entries(priorities).map(([v, label]) => (
                    <option key={v} value={v}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                {t.reason}
                <input
                  dir="auto"
                  maxLength={500}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </label>
              <button
                className="save"
                disabled={level === priority || !reason.trim()}
                onClick={() => send("priority")}
              >
                {t.save}
              </button>
            </section>
          ) : (
            <>
              {tasks.length ? (
                <label>
                  {t.select}
                  <select
                    aria-label={t.select}
                    value={selected?.task ?? ""}
                    onChange={(e) => {
                      pickTask(e.target.value);
                      reset();
                    }}
                  >
                    <option value="">{t.choose}</option>
                    {tasks.map((r) => (
                      <option key={r.task} value={r.task}>
                        {r.project} · {r.title} · {r.task.slice(0, 8)}
                      </option>
                    ))}
                  </select>
                </label>
              ) : (
                <p>{t.empty}</p>
              )}
              {selected && (
                <>
                  <label>
                    {t.target}
                    <input
                      dir="auto"
                      maxLength={120}
                      value={target}
                      onChange={(e) => {
                        setDestination({
                          task: selected.task,
                          name: e.target.value,
                        });
                        reset();
                      }}
                    />
                  </label>
                  {target.trim() === active.activity && <p>{t.duplicate}</p>}
                  {!preview && (
                    <button
                      disabled={
                        !target.trim() || target.trim() === active.activity
                      }
                      onClick={() => send("preview")}
                    >
                      {t.preview}
                    </button>
                  )}
                </>
              )}
              {preview && (
                <section className="proposal">
                  <strong>
                    {t.suggest} ·{" "}
                    {preview.suggestion === "switch" ? t.go : t.stay}
                  </strong>
                  <p dir="auto">{reasons[preview.reason]}</p>
                  <p>
                    {t.keep} · <bdi>{active.activity}</bdi> ·{" "}
                    {priorities[priority]}
                  </p>
                  <p>
                    {t.objective} · <bdi>{draft.objective}</bdi>
                  </p>
                  <p>
                    {t.savedNext} · <bdi>{active.packet.next_action}</bdi>
                  </p>
                  {draft.next_action !== active.packet.next_action && (
                    <p>
                      {t.next} · <bdi>{draft.next_action}</bdi>
                    </p>
                  )}
                  <p>
                    <bdi>{preview.target}</bdi> ·{" "}
                    {priorities[preview.target_priority]} ·{" "}
                    <bdi>{preview.title}</bdi>
                  </p>
                  <p>
                    {preview.commitment && t.commitment + " · "}
                    {preview.due
                      ? t.deadline + " · " + day(preview.due)
                      : t.unknown}
                  </p>
                  <p dir="auto">{t.cost}</p>
                  {!choice ? (
                    <section className="actions">
                      <button onClick={() => send("continue")}>
                        {choices.continue}
                      </button>
                      <button onClick={() => choose("later")}>
                        {choices.later}
                      </button>
                      <button onClick={() => choose("switch")}>
                        {choices.switch}
                      </button>
                    </section>
                  ) : (
                    <>
                      {choice === "later" ? (
                        <>
                          <label>
                            {t.date}
                            <input
                              type="date"
                              dir="ltr"
                              value={date}
                              onChange={(e) => setDate(e.target.value)}
                            />
                          </label>
                          <p dir="auto">{t.manual}</p>
                          <button
                            disabled={!date || date <= preview.day}
                            onClick={() => send("later")}
                          >
                            {t.later}
                          </button>
                        </>
                      ) : (
                        <>
                          <h3>
                            {t.switching} · <bdi>{active.activity}</bdi>
                          </h3>
                          <p>
                            {t.stop} · <bdi>{draft.stopping}</bdi>
                          </p>
                          <p>
                            {t.next} · <bdi>{draft.next_action}</bdi>
                          </p>
                          {!ready && <p dir="auto">{t.need}</p>}
                          <p dir="auto">
                            {choice === "switch" ? t.start : t.resume}
                          </p>
                          {prior && (
                            <label>
                              {t.return}
                              <select
                                aria-label={t.return}
                                value={choice}
                                onChange={(e) =>
                                  choose(e.target.value as "resume" | "switch")
                                }
                              >
                                <option value="switch">{choices.switch}</option>
                                <option value="resume">{choices.resume}</option>
                              </select>
                            </label>
                          )}
                          <p>
                            <bdi>{preview.target}</bdi> ·{" "}
                            <bdi>
                              {choice === "resume"
                                ? prior?.packet.next_action
                                : preview.title}
                            </bdi>
                          </p>
                          <button
                            className="save"
                            disabled={!ready}
                            onClick={() => send(choice)}
                          >
                            {t.confirm}
                          </button>
                        </>
                      )}
                      <button onClick={() => choose(undefined)}>
                        {t.cancel}
                      </button>
                    </>
                  )}
                </section>
              )}
            </>
          )}
        </>
      )}
      {!!pending?.length && (
        <section>
          <h3>{t.pending}</h3>
          {pending.map(
            (e) =>
              e.choice === "later" && (
                <p key={e.seq}>
                  <bdi>{day(e.revisit!)}</bdi> · <bdi>{e.target}</bdi> ·{" "}
                  <bdi>{e.title}</bdi>
                </p>
              ),
          )}
        </section>
      )}
      {!!events.length && (
        <details>
          <summary>
            {t.history} ({events.length})
          </summary>
          {events.map((e) => (
            <section key={e.seq}>
              <time>
                {format.format(new Date(e.recorded))} · {t.local}
              </time>
              <strong>
                <bdi>{e.activity}</bdi> · {choices[e.choice]}
              </strong>
              {e.choice === "priority" ? (
                <p>
                  {priorities[e.priority]} → {priorities[e.level]} ·{" "}
                  <bdi>{e.reason}</bdi>
                </p>
              ) : (
                <>
                  <p>
                    <bdi>{e.target}</bdi> · <bdi>{e.title}</bdi>
                    {e.revisit && " · " + day(e.revisit)}
                  </p>
                  <p>
                    {t.suggest} · {e.suggestion === "switch" ? t.go : t.stay} ·{" "}
                    {reasons[e.reason]}
                  </p>
                </>
              )}
            </section>
          ))}
        </details>
      )}
    </section>
  );
}
