import { useEffect, useState } from "react";
import { local } from "./desk-api";

type Snapshot = {
  id: string;
  version: number;
  approved_at: string;
  recipient: string;
  execution_revision: number;
};
type Packet = Snapshot & { text: string; earlier: boolean };

const t = {
  title: "Approved handoffs",
  empty: "No approved packages for this task.",
  load: "Could not load approved handoffs.",
  open: "Open package",
  reload: "Refresh packages",
  version: "Version",
  approval: "Approved locally",
  earlier: "Based on an earlier execution revision. Review before sharing.",
  unavailable:
    "This package is unavailable for delivery. Review the current assignment and evidence.",
  text: "Approved package text",
  copy: "Copy approved text",
  copied:
    "Copied. Paste into the intended recipient's channel to deliver it manually.",
  denied:
    "Clipboard unavailable. You can select the approved text and copy it manually.",
  checking: "Checking saved package…",
  note: "Check the recipient before pasting. Copying does not record delivery.",
};

export function HandoffSnapshots({
  path,
  refresh,
  format,
}: {
  path: string;
  refresh: number;
  format: Intl.DateTimeFormat;
}) {
  const [rows, setRows] = useState<Snapshot[]>([]);
  const [packet, show] = useState<Packet>();
  const [selected, select] = useState("");
  const [notice, setNotice] = useState("");
  const [failure, fail] = useState("");
  const [busy, setBusy] = useState(false);
  const [reload, retry] = useState(0);

  useEffect(() => {
    let live = true;
    local(path)
      .then((list) => {
        if (live) {
          setRows(list);
          fail("");
        }
      })
      .catch(() => {
        if (live) fail(t.load);
      });
    return () => {
      live = false;
    };
  }, [path, refresh, reload]);

  async function access(id: string, copy = false) {
    select(id);
    show(undefined);
    setBusy(true);
    setNotice(t.checking);
    fail("");
    try {
      const current: Packet = await local(path + "/" + encodeURIComponent(id));
      show(current);
      setNotice("");
      if (copy) {
        try {
          await navigator.clipboard.writeText(current.text);
          setNotice(t.copied);
        } catch {
          setNotice(t.denied);
        }
      }
    } catch {
      setNotice("");
      fail(t.unavailable);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-label={t.title}>
      <h4>{t.title}</h4>
      <button disabled={busy} onClick={() => retry(reload + 1)}>
        {t.reload}
      </button>
      {failure && <p role="alert">{failure}</p>}
      {notice && <p role="status">{notice}</p>}
      {!rows.length && !failure && <p>{t.empty}</p>}
      <ul className="handoff-history">
        {rows.map((row) => (
          <li key={row.id}>
            <button
              disabled={busy}
              aria-pressed={selected === row.id}
              onClick={() => access(row.id)}
            >
              {t.open} · {t.version} {row.version}
            </button>
            <p>
              <bdi>{row.recipient}</bdi> · {t.approval} ·{" "}
              <bdi>{format.format(new Date(row.approved_at))}</bdi>
            </p>
          </li>
        ))}
      </ul>
      {packet && (
        <section aria-label={t.text}>
          <h5>
            {t.text} · {t.version} {packet.version}
          </h5>
          <p dir="auto">{packet.recipient}</p>
          {packet.earlier && <p>{t.earlier}</p>}
          <pre dir="auto" tabIndex={0}>
            {packet.text}
          </pre>
          <p>{t.note}</p>
          <button disabled={busy} onClick={() => access(packet.id, true)}>
            {t.copy}
          </button>
        </section>
      )}
    </section>
  );
}
