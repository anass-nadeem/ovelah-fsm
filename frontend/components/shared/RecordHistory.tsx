"use client";

import { useEffect, useState } from "react";

type Entry = {
  id: number; action: string; comment: string;
  old_status: string | null; new_status: string | null; created_at: string;
};

export default function RecordHistory({ resource, id, version, compact = false }: {
  resource: "quotations" | "invoices" | "jobs" | "credits";
  id: number;
  version: string;
  compact?: boolean;
}) {
  const [open, setOpen] = useState(!compact);
  const [entries, setEntries] = useState<Entry[]>([]);
  const [error, setError] = useState("");
  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    fetch(`http://127.0.0.1:8000/history/${resource}/${id}`, { signal: controller.signal })
      .then(async response => {
        if (!response.ok) throw new Error("Could not load record history.");
        setEntries(await response.json());
        setError("");
      }).catch(error => { if (!controller.signal.aborted) setError(error.message); });
    return () => controller.abort();
  }, [resource, id, version, open]);
  const sync = entries.find(entry => entry.action === "quotation_updated");
  const content = <div className="space-y-3 pt-3 text-sm">
    {error && <p role="alert" className="text-red-700">{error}</p>}
    {sync && <p className="rounded-lg border border-amber-200 bg-amber-50 p-3 text-amber-900">{sync.comment}</p>}
    {!error && entries.length === 0 && <p className="text-gray-500">No changes recorded yet.</p>}
    {entries.map(entry => <div key={entry.id} className="border-t border-gray-100 pt-2">
      <p className="text-xs text-gray-500">{new Date(entry.created_at).toLocaleString()}</p>
      {entry.old_status && <p className="font-medium">{entry.old_status} → {entry.new_status}</p>}
      <p className="whitespace-pre-wrap break-words">{entry.comment}</p>
    </div>)}
  </div>;
  if (compact) return <details className="mt-2 text-left" onToggle={event => setOpen(event.currentTarget.open)}>
    <summary className="cursor-pointer text-xs text-gray-600">History</summary>{open && content}
  </details>;
  return <section aria-label="Record history" className="mt-4 border-t border-gray-200 pt-3">
    <h2 className="text-sm font-semibold text-gray-700">History</h2>{content}
  </section>;
}
