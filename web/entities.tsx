import { useRef, useState } from "react";
import { local } from "./desk-api";

type Kind = "person" | "topic";
type Entity = { id: string; kind: Kind; name: string; detail: string };
type Event = Entity & {
  seq: number;
  action: "create" | "link" | "unlink";
  recorded: string;
};
type Review = {
  revision: number;
  links: Entity[];
  candidates: Entity[];
  history: Event[];
  more: boolean;
};
type Command =
  | { action: "create"; kind: Kind; name: string; detail: string }
  | { action: "link" | "unlink"; entity: string };

const kinds = { person: "Person", topic: "Topic" };
const actions = {
  create: "Created and linked",
  link: "Linked",
  unlink: "Unlinked",
};
const t = {
  title: "Review entity links",
  close: "Close entity review",
  search: "Search people and topics",
  find: "Find matches",
  searchResults: "Search results",
  textMatches: "Name matches in this capture",
  none: "No matches. Search the local directory or add a new record.",
  more: "More matches exist. Narrow your search.",
  note: "A matching name is a suggestion. Check the kind and distinguishing detail before linking.",
  links: "Confirmed links",
  unlinked: "No confirmed links.",
  create: "Create and link",
  link: "Confirm link",
  unlink: "Remove link",
  kind: "Entity kind",
  name: "Entity name",
  detail: "Distinguishing detail",
  history: "Entity link history",
  loading: "Updating entity review…",
  load: "Could not load entity review. Try Find matches again.",
  invalid: "Enter a name with visible text.",
  conflict:
    "The review changed or that record already exists. Find matches again.",
  failed:
    "Save unconfirmed. Keep the same choice to retry, or find matches again.",
};

function Label({ entity }: { entity: Entity }) {
  return (
    <span>
      {kinds[entity.kind]} · <bdi>{entity.name}</bdi>
      {entity.detail && (
        <>
          {" "}
          · <bdi>{entity.detail}</bdi>
        </>
      )}
    </span>
  );
}

function actionLabel(action: string, entity: Entity) {
  return [action, kinds[entity.kind], entity.name, entity.detail]
    .filter(Boolean)
    .join(" ");
}

export function EntityLinks({
  capture,
  format,
}: {
  capture: string;
  format: Intl.DateTimeFormat;
}) {
  const [open, show] = useState(false);
  const [view, setView] = useState<Review>();
  const [query, setQuery] = useState("");
  const [searched, setSearched] = useState("");
  const [kind, setKind] = useState<Kind>("person");
  const [name, setName] = useState("");
  const [detail, setDetail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const retry = useRef<{ key: string; id: string } | undefined>(undefined);
  const path = "/api/captures/" + encodeURIComponent(capture) + "/entities";

  async function load(value: string) {
    const data: Review = await local(path + "?q=" + encodeURIComponent(value));
    setView(data);
    setSearched(value);
  }

  async function find(value: string) {
    setBusy(true);
    fail("");
    try {
      await load(value.trim());
    } catch {
      setView(undefined);
      fail(t.load);
    } finally {
      setBusy(false);
    }
  }

  async function decide(command: Command) {
    if (!view) return;
    const body = { ...command, approved: true, previous: view.revision };
    const key = JSON.stringify(body);
    if (retry.current?.key !== key)
      retry.current = { key, id: crypto.randomUUID() };
    setBusy(true);
    fail("");
    try {
      await local(path, { ...body, id: retry.current.id });
      retry.current = undefined;
      if (command.action === "create") {
        setName("");
        setDetail("");
      }
    } catch (e) {
      const code = e instanceof Error ? e.message : "";
      fail(code === "409" ? t.conflict : code === "422" ? t.invalid : t.failed);
      setBusy(false);
      return;
    }
    await find(searched);
  }

  if (!open)
    return (
      <button
        onClick={() => {
          show(true);
          void find(query);
        }}
      >
        {t.title}
      </button>
    );
  return (
    <section className="interpretation core" aria-label={t.title}>
      <fieldset className="review-capture" disabled={busy}>
        <legend>{t.title}</legend>
        <button onClick={() => show(false)}>{t.close}</button>
        {busy && <p role="status">{t.loading}</p>}
        {error && <p role="alert">{error}</p>}
        <form
          className="actions"
          onSubmit={(e) => {
            e.preventDefault();
            void find(query);
          }}
        >
          <label>
            {t.search}
            <input
              dir="auto"
              maxLength={200}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <button type="submit">{t.find}</button>
        </form>
        {view && (
          <>
            <section aria-label={t.links}>
              <h4>{t.links}</h4>
              {view.links.length === 0 && <p>{t.unlinked}</p>}
              {view.links.map((entity) => (
                <div className="actions" key={entity.id}>
                  <Label entity={entity} />
                  <button
                    aria-label={actionLabel(t.unlink, entity)}
                    onClick={() =>
                      decide({ action: "unlink", entity: entity.id })
                    }
                  >
                    {t.unlink}
                  </button>
                </div>
              ))}
            </section>
            <section aria-label={searched ? t.searchResults : t.textMatches}>
              <h4>{searched ? t.searchResults : t.textMatches}</h4>
              <p>{view.candidates.length ? t.note : t.none}</p>
              {view.candidates.map((entity) => (
                <div className="actions" key={entity.id}>
                  <Label entity={entity} />
                  <button
                    aria-label={actionLabel(t.link, entity)}
                    onClick={() =>
                      decide({ action: "link", entity: entity.id })
                    }
                  >
                    {t.link}
                  </button>
                </div>
              ))}
              {view.more && <p>{t.more}</p>}
            </section>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (name.trim())
                  void decide({ action: "create", kind, name, detail });
              }}
            >
              <div className="packet-fields">
                <label>
                  {t.kind}
                  <select
                    value={kind}
                    onChange={(e) => setKind(e.target.value as Kind)}
                  >
                    {Object.entries(kinds).map(([value, label]) => (
                      <option key={value} value={value}>
                        {label}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  {t.name}
                  <input
                    dir="auto"
                    maxLength={120}
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </label>
                <label>
                  {t.detail}
                  <input
                    dir="auto"
                    maxLength={160}
                    value={detail}
                    onChange={(e) => setDetail(e.target.value)}
                  />
                </label>
              </div>
              <button type="submit" disabled={!name.trim()}>
                {t.create}
              </button>
            </form>
            {!!view.history.length && (
              <details>
                <summary>
                  {t.history} ({view.history.length})
                </summary>
                {view.history.map((event) => (
                  <p key={event.seq}>
                    {actions[event.action]} · <Label entity={event} /> ·{" "}
                    <bdi>{format.format(new Date(event.recorded))}</bdi>
                  </p>
                ))}
              </details>
            )}
          </>
        )}
      </fieldset>
    </section>
  );
}
