import { useState } from "react";

type Hit = {
  path: string;
  digest: string;
  line: number;
  text: string;
  truncated: boolean;
};
export type DocumentResults = {
  matches: Hit[];
  checked: number;
  skipped: number;
  limited: boolean;
};

const t = {
  title: "Search source text",
  terms: "Search words",
  file: "Exact relative file path (optional)",
  permission:
    "Search reads up to 24 files in the selected formats recorded in the approved scan. Each matching line must contain all search words. Files changed since the scan are skipped.",
  submit: "Approve search",
  checked: "Files checked",
  skipped: "Skipped during read",
  limited:
    "Results are limited. Enter an exact relative path to narrow the search.",
  empty: "No matching lines in the files checked.",
  line: "Line",
  preview: "Review matching line",
  everything: "Everything query template",
  query: "Copyable Everything query",
  manual:
    "Paste this in Everything on Windows with regex mode off. Add a filename fragment if needed. To use a result in FoReSt, enter its path relative to this source in the exact path field. Review a new scan first if the file is absent from the approved list.",
};

function everythingQuery(root: string, recursive: boolean, formats: string[]) {
  const path = root.replaceAll("/", "\\").replace(/\\+$/, "");
  if (!/^[A-Za-z]:\\.+/.test(path) || /["\r\n]/.test(path)) return "";
  const folder = recursive ? '"' + path + '\\"' : 'parent:"' + path + '"';
  return folder + " ext:" + formats.join(";");
}

export function DocumentSearch({
  root,
  recursive,
  formats,
  find,
  open,
}: {
  root: string;
  recursive: boolean;
  formats: string[];
  find: (
    query: string,
    path: string | null,
  ) => Promise<DocumentResults | undefined>;
  open: (hit: Hit) => void;
}) {
  const [results, setResults] = useState<DocumentResults>();
  const template = everythingQuery(root, recursive, formats);
  return (
    <details className="document-search">
      <summary>{t.title}</summary>
      <form
        onSubmit={async (event) => {
          event.preventDefault();
          const fields = new FormData(event.currentTarget);
          const query = String(fields.get("query") ?? "").trim();
          const path = String(fields.get("path") ?? "")
            .trim()
            .replaceAll("\\", "/");
          setResults(undefined);
          setResults(await find(query, path || null));
        }}
      >
        <p>{t.permission}</p>
        <label>
          {t.terms}
          <input
            name="query"
            type="search"
            dir="auto"
            required
            maxLength={160}
          />
        </label>
        <label>
          {t.file}
          <input name="path" dir="auto" maxLength={2048} />
        </label>
        <button className="save">{t.submit}</button>
      </form>
      {results && (
        <section>
          <p role="status">
            {t.checked} {results.checked} · {t.skipped} {results.skipped}
          </p>
          {results.limited && <p>{t.limited}</p>}
          {!results.matches.length && <p>{t.empty}</p>}
          {results.matches.map((hit) => (
            <section className="file" key={hit.path + ":" + hit.line}>
              <strong>
                <bdi>{hit.path}</bdi> · {t.line} {hit.line}
              </strong>
              <p className="search-snippet" dir="auto">
                {hit.text}
                {hit.truncated ? "…" : ""}
              </p>
              <button onClick={() => open(hit)}>{t.preview}</button>
            </section>
          ))}
        </section>
      )}
      {template && (
        <details>
          <summary>{t.everything}</summary>
          <p>{t.manual}</p>
          <label>
            {t.query}
            <input
              dir="ltr"
              readOnly
              value={template}
              onFocus={(event) => event.target.select()}
            />
          </label>
        </details>
      )}
    </details>
  );
}
