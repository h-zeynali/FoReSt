import { useEffect, useRef, useState } from "react";
import { isAiExcerpt } from "./sources";
import {
  local,
  type Pack,
  type Item,
  type Entry,
  type Draft,
  type Options,
  type Review,
  type Quote,
  type PackEntity,
} from "./desk-api";
import { PriorExchanges } from "./prior-exchanges";
import "./context-review.css";

const t = {
  automatic: "Automatic",
  long: "Use up to 50,000 characters in the prompt.",
  chooseField: "Select at least one checkpoint field.",
  approved: "Confirmed",
  cancel: "Cancel selection",
  purpose: "Purpose",
  prompt: "Prompt",
  terms: "Search terms",
  reset: "Use prompt terms",
  output: "Desired output",
  provider: "Provider (optional)",
  model: "Model (optional)",
  coverage: "Coverage",
  limit: "Character limit",
  newer: "Newer versions available",
  sources: "Optional evidence",
  none: "None",
  session: "Session checkpoint",
  compare: "Compare from version",
  later: "Recorded after this pack",
  mismatch: "Different pinned version",
  missing: "Not recorded",
  loadError:
    "Could not load local sources or sessions. Cancel and reopen to retry.",
  preview: "Preview selection",
  refresh: "Update preview",
  stale: "Your selections changed. Update the preview before approval.",
  error: "Check the ranges, fields and character limit, then preview again.",
  unavailable:
    "Evidence unavailable or changed. Review the sources and update the preview.",
  offline: "Save unconfirmed. Retry without editing to reuse this request ID.",
  previewError: "Preview failed. Check the server and try again.",
  members: "Pack statements",
  included: "Included",
  omitted: "Omitted",
  changed: "Selection changes",
  added: "Added",
  noRationale:
    "Decision rationale is not recorded separately. Inspect the capture for supporting details.",
  removed: "Removed",
  inspect: "Inspect capture",
  historical: "Historical capture",
  private:
    "Only selected lines will be copied. Check them for private information.",
  quote: "Add quotation",
  remove: "Remove quotation",
  first: "First line",
  last: "Last line",
  path: "Include historical relative path",
  missingSource: "Capture unavailable",
  material: "Material to copy",
  characters: "characters",
  tokens: "Token estimate unavailable",
  overflow:
    "Required text exceeds the limit. Shorten it or increase the limit.",
  empty: "No evidence selected. Refine the terms or choose evidence manually.",
  approve: "Approve and save locally",
  prefer: "Preferred for purpose",
  saving: "Working…",
  compareHint:
    "The change list uses revision IDs. Removed revisions are historical.",
  noMatch:
    "No matching statements. Refine the terms or choose evidence manually.",
};
const purposes = {
  question: "Answer a question",
  resume: "Resume work",
  compare: "Compare decisions",
};
const caps = { minimal: 2000, standard: 6000, comprehensive: 16000 };
const modes = {
  include: "Include",
  pin: "Pin",
  exclude: "Exclude",
  competing: "Competing claim",
};
const reasons: Record<string, string> = {
  phrase: "Phrase match",
  terms: "Matched terms",
  included: "Selected by you",
  pinned: "Pinned",
  excluded: "Excluded",
  unmatched: "No match",
  budget: "Over budget",
  related: "Shared capture",
  resume: "Unfiltered resume",
  coverage: "Comprehensive coverage",
  entity_link: "Confirmed entity link",
};
const fields = {
  objective: "Objective",
  completed: "Completed work",
  pending: "Pending work",
  decisions: "Decisions",
  problems: "Problems",
  stopping: "Stopping point",
  next_action: "Next action",
};
type Checkpoint = {
  seq: number;
  activity: string;
  recorded: string;
  action: string;
  packet: Record<string, string | number | null>;
};
type Capture = { id: string; origin: string; text: string };
type Props = {
  pack: Pack;
  versions: Pack[];
  history: Entry[];
  items: Map<number, Item>;
  initial: Draft;
  initialEntity?: string;
  previous?: Review;
  format: Intl.DateTimeFormat;
  cancel: () => void;
  saved: (entry: Entry) => void;
};
const defaults: Options = {
  purpose: "question",
  terms: null,
  coverage: "standard",
  limit: null,
  include: [],
  pin: [],
  exclude: [],
  competing: [],
  quotes: [],
  checkpoint: null,
  fields: [],
  compare: null,
  output: "",
};
const resetEvidence = {
  include: [],
  pin: [],
  exclude: [],
  competing: [],
  quotes: [],
  checkpoint: null,
  fields: [],
  compare: null,
  exchanges: [],
};

export function ContextReview({
  pack,
  versions,
  history,
  items,
  initial,
  initialEntity,
  previous,
  format,
  cancel,
  saved,
}: Props) {
  const [draft, setDraft] = useState(() => ({
    ...initial,
    id: crypto.randomUUID(),
  }));
  const [options, setOptions] = useState<Options>(() => ({
    ...(previous?.manifest.options ?? defaults),
    ...(initialEntity ? { entity: initialEntity } : {}),
    exchanges: [],
  }));
  const [sources, setSources] = useState(new Map<string, Capture>());
  const [sessions, setSessions] = useState<Checkpoint[]>([]);
  const [entities, setEntities] = useState<PackEntity[]>([]);
  const [entityError, setEntityError] = useState(false);
  const [loadError, setLoadError] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [review, setReview] = useState<Review | undefined>(previous);
  const [prior, setPrior] = useState<number[]>();
  const [dirty, setDirty] = useState(true);
  const results = useRef<HTMLHeadingElement>(null);
  const extraPacks = options.extra_packs ?? [];
  const extraQuery = extraPacks.map((id) => "extra=" + id).join("&");
  const multiPack = extraPacks.length > 0;
  const extras = versions.filter(
    (version) => version.activity !== pack.activity,
  );
  useEffect(() => {
    Promise.all([local("/api/captures"), local("/api/sessions")])
      .then(([captures, checkpoints]) => {
        setSources(new Map(captures.map((c: Capture) => [c.id, c])));
        setSessions(
          checkpoints.filter((s: Checkpoint) => s.activity === pack.activity),
        );
      })
      .catch(() => setLoadError(true));
  }, [pack.activity]);
  useEffect(() => {
    let active = true;
    setEntities([]);
    setEntityError(false);
    local("/api/ai-desk/packs/" + pack.id + "/entities?" + extraQuery)
      .then((rows) => {
        if (active) setEntities(rows);
      })
      .catch(() => {
        if (active) setEntityError(true);
      });
    return () => {
      active = false;
    };
  }, [pack.id, extraQuery]);
  const missingEntity =
    !!options.entity && !entities.some((e) => e.id === options.entity);
  const checkpoint = sessions.find((s) => s.seq === options.checkpoint);
  const date = (value: string) => format.format(new Date(value));
  const manifest = review?.manifest;
  const current = manifest?.selected ?? [];
  const added = current.filter((r) => !prior?.includes(r));
  const removed = (prior ?? []).filter((r) => !current.includes(r));
  const variants = versions.filter(
    (v) => v.activity === pack.activity && v.id !== pack.id,
  );
  const tooLong = Array.from(draft.prompt).length > 50000;
  const needsField = !!(options.checkpoint && !options.fields.length);
  const invalid =
    !draft.prompt.trim() ||
    tooLong ||
    needsField ||
    missingEntity ||
    (multiPack && !options.entity);
  function change(values: Partial<Options>, edits: Partial<Draft> = {}) {
    setOptions({ ...options, ...values });
    setDraft({ ...draft, ...edits, id: crypto.randomUUID() });
    setDirty(true);
    setMessage("");
  }
  function changeLinkedScope(values: Partial<Options>) {
    setReview(undefined);
    setPrior(undefined);
    change({ ...resetEvidence, ...values });
  }
  async function submit(approve: boolean) {
    setBusy(true);
    setMessage("");
    const { id, ...input } = draft;
    try {
      if (approve && review && !dirty && !review.blocked) {
        const record = await local("/api/ai-desk", {
          ...draft,
          selection: options,
          approved: true,
          stamp: review.stamp,
        });
        saved({ ...record, responses: [] });
      } else {
        const next = await local("/api/ai-desk/preview", {
          ...input,
          selection: options,
        });
        setPrior(manifest?.selected);
        setReview(next);
        setDirty(false);
        requestAnimationFrame(() => results.current?.focus());
      }
    } catch (error) {
      if (
        error instanceof Error &&
        ["404", "409", "422"].includes(error.message)
      ) {
        setDirty(true);
        setMessage(error.message === "422" ? t.error : t.unavailable);
      } else setMessage(approve ? t.offline : t.previewError);
    } finally {
      setBusy(false);
    }
  }
  return (
    <fieldset className="core review" disabled={busy}>
      <div className="review-row">
        <strong>
          <bdi>{pack.activity}</bdi> · v{pack.version} · {date(pack.created_at)}
        </strong>
        <button onClick={cancel}>{t.cancel}</button>
      </div>
      {variants.some((v) => v.version > pack.version) && <p>{t.newer}</p>}
      <label>
        {t.prompt}
        <textarea
          dir="auto"
          value={draft.prompt}
          onChange={(e) => change({}, { prompt: e.target.value })}
        />
      </label>
      <div className="selectors">
        <label>
          {t.purpose}
          <select
            value={options.purpose}
            onChange={(e) => change({ purpose: e.target.value })}
          >
            {Object.entries(purposes).map(([v, label]) => (
              <option key={v} value={v}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.terms}
          <input
            dir="auto"
            value={options.terms ?? draft.prompt.replace(/\s+/g, " ")}
            onChange={(e) => change({ terms: e.target.value })}
          />
        </label>
      </div>
      {options.terms !== null && (
        <button onClick={() => change({ terms: null })}>{t.reset}</button>
      )}
      {extras.length > 0 && (
        <details open={multiPack || undefined}>
          <summary>Additional activity packs</summary>
          <p>Choose one saved version per activity within this scope.</p>
          {extras.map((other) => {
            const checked = extraPacks.includes(other.id);
            return (
              <label className="tick" key={other.id}>
                <input
                  type="checkbox"
                  checked={checked}
                  disabled={
                    !checked &&
                    (extraPacks.length >= 9 ||
                      extras.some(
                        (p) =>
                          p.activity === other.activity &&
                          extraPacks.includes(p.id),
                      ))
                  }
                  onChange={() =>
                    changeLinkedScope({
                      extra_packs: checked
                        ? extraPacks.filter((id) => id !== other.id)
                        : [...extraPacks, other.id],
                    })
                  }
                />
                <span>
                  <bdi>{other.activity}</bdi> · v{other.version} · Pack{" "}
                  {other.id}
                </span>
              </label>
            );
          })}
        </details>
      )}
      <label>
        Linked person or topic
        <select
          dir="auto"
          value={options.entity ?? ""}
          onChange={(e) =>
            changeLinkedScope({ entity: e.target.value || null })
          }
        >
          <option value="">
            {multiPack ? "Choose a confirmed link" : "All pack statements"}
          </option>
          {missingEntity && (
            <option value={options.entity!} disabled>
              Earlier link unavailable
            </option>
          )}
          {entities.map((entity) => (
            <option key={entity.id} value={entity.id}>
              {entity.kind === "person" ? "Person" : "Topic"} · {entity.name}
              {entity.detail ? " · " + entity.detail : ""}
            </option>
          ))}
        </select>
      </label>
      {entityError && (
        <p role="alert">
          Could not load pack links. Reopen selection to retry.
        </p>
      )}
      {options.entity && (
        <p>
          Only confirmed links in the selected packs qualify. Search terms order
          the results.
        </p>
      )}
      <label>
        {t.output}
        <input
          dir="auto"
          maxLength={4000}
          value={options.output}
          onChange={(e) => change({ output: e.target.value })}
        />
      </label>
      <div className="selectors">
        <label>
          {t.coverage}
          <select
            value={options.coverage}
            onChange={(e) =>
              change({
                coverage: e.target.value as Options["coverage"],
                limit: null,
              })
            }
          >
            {Object.entries(caps).map(([key, value]) => (
              <option key={key} value={key}>
                {key} · {value}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.limit}
          <input
            type="number"
            min={1}
            max={1000000}
            value={options.limit ?? caps[options.coverage]}
            onChange={(e) => change({ limit: Number(e.target.value) })}
          />
        </label>
      </div>
      {!options.entity && !multiPack && (
        <>
          <details
            open={
              !!previous?.manifest.options.checkpoint ||
              !!previous?.manifest.options.compare
            }
          >
            <summary>{t.sources}</summary>
            {loadError && <p role="alert">{t.loadError}</p>}
            <label>
              {t.session}
              <select
                disabled={!sessions.length}
                value={options.checkpoint ?? ""}
                onChange={(e) =>
                  change({
                    checkpoint: Number(e.target.value) || null,
                    fields: [],
                  })
                }
              >
                <option value="">{t.none}</option>
                {sessions.map((s) => (
                  <option key={s.seq} value={s.seq}>
                    #{s.seq} · {s.action} · {date(s.recorded)}{" "}
                    {s.packet.version && " · v" + s.packet.version}
                  </option>
                ))}
              </select>
            </label>
            {checkpoint && (
              <>
                {checkpoint.recorded > pack.created_at && <p>{t.later}</p>}
                {checkpoint.packet.version &&
                  checkpoint.packet.version !== pack.version && (
                    <p>{t.mismatch}</p>
                  )}
                {Object.entries(fields).map(([key, label]) => (
                  <label key={key} className="tick">
                    <input
                      type="checkbox"
                      checked={options.fields.includes(key)}
                      onChange={(e) =>
                        change({
                          fields: e.target.checked
                            ? [...options.fields, key]
                            : options.fields.filter((f) => f !== key),
                        })
                      }
                    />
                    <span>
                      {label} · <bdi>{checkpoint.packet[key] || t.missing}</bdi>
                    </span>
                  </label>
                ))}
              </>
            )}
            <label>
              {t.compare}
              <select
                disabled={!variants.length}
                value={options.compare ?? ""}
                onChange={(e) =>
                  change({ compare: Number(e.target.value) || null })
                }
              >
                <option value="">{t.none}</option>
                {variants.map((v) => (
                  <option key={v.id} value={v.id}>
                    v{v.version} · {date(v.created_at)}
                  </option>
                ))}
              </select>
            </label>
            {options.compare && <p>{t.compareHint}</p>}
          </details>
          <PriorExchanges
            history={history.filter(
              (entry) => !entry.assembly?.manifest.options.extra_packs?.length,
            )}
            versions={versions}
            date={date}
            reset={!!previous?.manifest.options.exchanges?.length}
            selected={options.exchanges ?? []}
            onChange={(exchanges) => change({ exchanges })}
          />
        </>
      )}
      <div className="selectors">
        {(["provider", "model"] as const).map((key) => (
          <label key={key}>
            {t[key]}
            <input
              maxLength={120}
              dir="auto"
              value={draft[key] ?? ""}
              onChange={(e) => change({}, { [key]: e.target.value || null })}
            />
          </label>
        ))}
      </div>
      <button className="save" disabled={invalid} onClick={() => submit(false)}>
        {t.preview}
      </button>
      {review && manifest && (
        <>
          <h3 ref={results} tabIndex={-1}>
            {t.members} · {current.length} / {manifest.decisions.length}
          </h3>
          {!dirty && prior && (added.length > 0 || removed.length > 0) && (
            <p>
              {t.changed} · {t.added} {added.join(", ") || "—"} · {t.removed}{" "}
              {removed.join(", ") || "—"}
            </p>
          )}
          {!dirty &&
            manifest.decisions.every((d) => d.reason === "unmatched") && (
              <p>{t.noMatch}</p>
            )}
          <EvidenceList
            manifest={manifest}
            dirty={dirty}
            items={items}
            sources={sources}
            date={date}
            options={options}
            change={change}
          />
          {dirty ? (
            <button
              className="save"
              disabled={invalid}
              onClick={() => submit(false)}
            >
              {t.refresh}
            </button>
          ) : (
            <>
              <h3>{t.material}</h3>
              <p>
                {manifest.size} / {manifest.limit} {t.characters} · {t.tokens}
              </p>
              <pre dir="auto" tabIndex={0}>
                {review.material}
              </pre>
              {review.blocked && (
                <p role="alert">
                  {manifest.size > manifest.limit ? t.overflow : t.empty}
                </p>
              )}
              <button
                className="save"
                disabled={invalid || review.blocked}
                onClick={() => submit(true)}
              >
                {t.approve}
              </button>
            </>
          )}
        </>
      )}
      <p role="status">
        {busy
          ? t.saving
          : message ||
            (tooLong
              ? t.long
              : needsField
                ? t.chooseField
                : dirty && review
                  ? t.stale
                  : "")}
      </p>
    </fieldset>
  );
}
type EvidenceProps = Pick<Props, "items"> & {
  manifest: Review["manifest"];
  dirty: boolean;
  sources: Map<string, Capture>;
  date: (value: string) => string;
  options: Options;
  change: (patch: Partial<Options>) => void;
};

function EvidenceList({
  manifest,
  dirty,
  items,
  sources,
  date,
  options,
  change,
}: EvidenceProps) {
  const current = manifest.selected;
  function choose(rev: number, mode: string) {
    const updates = { ...options };
    for (const key of Object.keys(modes) as (keyof typeof modes)[]) {
      updates[key] = options[key].filter((r) => r !== rev);
      if (key === mode) updates[key].push(rev);
    }
    if (mode === "exclude")
      updates.quotes = options.quotes.filter((q) => q.rev !== rev);
    change(updates);
  }
  function updateQuote(quote: Quote, patch?: Partial<Quote>) {
    change({
      quotes: options.quotes.flatMap((q) =>
        q !== quote ? [q] : patch ? [{ ...q, ...patch }] : [],
      ),
    });
  }

  return (
    <>
      {" "}
      {manifest.decisions.map((d) => {
        const rev = d.rev;
        const item = items.get(rev)!;
        const capture = sources.get(item.source);
        const mode =
          (Object.keys(modes) as (keyof typeof modes)[]).find((key) =>
            options[key].includes(rev),
          ) ?? "";
        return (
          <article key={rev}>
            <div>
              <b>
                K{rev} · {item.kind} · {t.approved} {date(item.approved_at)}
              </b>
              <select
                aria-label={"K" + rev}
                value={mode}
                onChange={(e) => choose(rev, e.target.value)}
              >
                <option value="">{t.automatic}</option>
                {Object.entries(modes).map(([v, label]) => (
                  <option key={v} value={v}>
                    {label}
                  </option>
                ))}
              </select>
            </div>
            <p dir="auto">{item.text}</p>
            {item.kind === "decision" && (
              <p className="review-reason">{t.noRationale}</p>
            )}
            {!dirty && (
              <p className="review-reason">
                {current.includes(rev) ? t.included : t.omitted} ·{" "}
                {reasons[d.reason]} <bdi>{d.matches.join(", ")}</bdi>
                {current.includes(rev) && d.preferred && " · " + t.prefer}
              </p>
            )}
            <details>
              <summary>{t.inspect}</summary>
              {capture ? (
                <>
                  <p dir="auto">
                    {capture.origin === "quick_capture"
                      ? capture.id
                      : isAiExcerpt(capture.origin)
                        ? capture.origin
                        : t.historical + " · " + capture.origin}
                  </p>
                  <ol>
                    {capture.text
                      .split(/\r\n|[\r\n\v\f\x1c-\x1e\x85\u2028\u2029]/)
                      .filter((line, i, all) => line || i < all.length - 1)
                      .map((line, i) => (
                        <li dir="auto" key={i}>
                          {line}
                        </li>
                      ))}
                  </ol>
                  <p>{t.private}</p>
                  {options.quotes
                    .filter((q) => q.rev === rev)
                    .map((q, i) => (
                      <section key={i}>
                        <div className="selectors">
                          {(["first", "last"] as const).map((k) => (
                            <label key={k}>
                              {t[k]}
                              <input
                                type="number"
                                min={1}
                                value={q[k]}
                                onChange={(e) =>
                                  updateQuote(q, {
                                    [k]: Number(e.target.value),
                                  })
                                }
                              />
                            </label>
                          ))}
                        </div>
                        {capture.origin !== "quick_capture" &&
                          !isAiExcerpt(capture.origin) && (
                            <label className="tick">
                              <input
                                type="checkbox"
                                checked={q.path}
                                onChange={(e) =>
                                  updateQuote(q, { path: e.target.checked })
                                }
                              />
                              {t.path}
                            </label>
                          )}
                        <button onClick={() => updateQuote(q)}>
                          {t.remove}
                        </button>
                      </section>
                    ))}
                  <button
                    disabled={mode === "exclude"}
                    onClick={() =>
                      change({
                        quotes: [
                          ...options.quotes,
                          { rev, first: 1, last: 1, path: false },
                        ],
                      })
                    }
                  >
                    {t.quote}
                  </button>
                </>
              ) : (
                <p>{t.missingSource}</p>
              )}
            </details>
          </article>
        );
      })}
    </>
  );
}
