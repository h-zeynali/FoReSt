import { useState } from "react";
import { local, type Pack, type PackEntity } from "./desk-api";

type Match = Omit<Pack, "revisions"> & { linked_captures: number };
const base = "/api/ai-desk/discovery";

export function EntityPackDiscovery({
  format,
  choose,
}: {
  format: Intl.DateTimeFormat;
  choose: (pack: number, entity: string) => Promise<void>;
}) {
  const [entities, setEntities] = useState<PackEntity[]>();
  const [entity, setEntity] = useState("");
  const [matches, setMatches] = useState<Match[]>();
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const numbers = new Intl.NumberFormat(format.resolvedOptions().locale);

  async function load() {
    setBusy(true);
    setMatches(undefined);
    fail("");
    try {
      const rows: PackEntity[] = await local(base + "/entities");
      setEntities(rows);
      setEntity((id) => (rows.some((row) => row.id === id) ? id : ""));
    } catch {
      setEntities(undefined);
      fail("Could not load confirmed links. Try again.");
    } finally {
      setBusy(false);
    }
  }

  async function find() {
    setBusy(true);
    setMatches(undefined);
    fail("");
    try {
      setMatches(
        await local(base + "/packs?entity=" + encodeURIComponent(entity)),
      );
    } catch {
      fail("Could not load matching packs. Try again.");
    } finally {
      setBusy(false);
    }
  }

  async function open(id: number) {
    setBusy(true);
    fail("");
    try {
      await choose(id, entity);
    } catch {
      setMatches(undefined);
      fail("The pack is unavailable. Find matching packs again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <details
      onToggle={(e) => {
        if (e.currentTarget.open && !entities && !busy) void load();
      }}
    >
      <summary>Find packs by confirmed link</summary>
      <fieldset disabled={busy} className="core">
        <button onClick={load}>Refresh linked people and topics</button>
        {busy && <p role="status">Checking confirmed links…</p>}
        {error && <p role="alert">{error}</p>}
        {entities?.length === 0 && (
          <p>No confirmed links in saved packs in this scope.</p>
        )}
        {!!entities?.length && (
          <>
            <label>
              Person or topic to find
              <select
                dir="auto"
                value={entity}
                onChange={(e) => {
                  setEntity(e.target.value);
                  setMatches(undefined);
                  fail("");
                }}
              >
                <option value="">Choose a confirmed link</option>
                {entities.map((row) => (
                  <option key={row.id} value={row.id}>
                    {row.kind === "person" ? "Person" : "Topic"} · {row.name}
                    {row.detail ? " · " + row.detail : ""}
                  </option>
                ))}
              </select>
            </label>
            <button disabled={!entity} onClick={find}>
              Find matching packs
            </button>
          </>
        )}
        {matches?.length === 0 && (
          <p role="status">No matching saved packs in this scope.</p>
        )}
        {matches?.map((row) => (
          <div className="actions" key={row.id}>
            <span>
              <bdi>{row.activity}</bdi> · Version {numbers.format(row.version)}
              {" · "}
              <bdi>{format.format(new Date(row.created_at))}</bdi>
              {" · "}Linked captures {numbers.format(row.linked_captures)}
            </span>
            <button
              aria-label={`Review pack · ${row.activity} · Version ${row.version}`}
              onClick={() => open(row.id)}
            >
              Review pack
            </button>
          </div>
        ))}
      </fieldset>
    </details>
  );
}
