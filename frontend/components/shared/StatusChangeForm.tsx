"use client";

import { useId, useState } from "react";

export default function StatusChangeForm({ currentStatus, statuses, busy = false, onChange }: {
  currentStatus: string;
  statuses: string[];
  busy?: boolean;
  onChange: (status: string, comment: string) => Promise<void>;
}) {
  const id = useId();
  const [status, setStatus] = useState(currentStatus);
  const [comment, setComment] = useState("");
  return (
    <form className="space-y-3" onSubmit={event => {
      event.preventDefault();
      if (status !== currentStatus && comment.trim()) void onChange(status, comment.trim());
    }}>
      <label htmlFor={id + "-status"} className="block text-sm font-medium text-gray-700">
        Change status
      </label>
      <select id={id + "-status"} value={status} disabled={busy}
        onChange={event => setStatus(event.target.value)}
        className="w-full rounded-lg border border-gray-300 bg-white px-3 py-2 text-sm">
        {Array.from(new Set([currentStatus, ...statuses])).map(value => <option key={value}>{value}</option>)}
      </select>
      <label htmlFor={id + "-comment"} className="block text-sm font-medium text-gray-700">
        Reason for change (required)
      </label>
      <textarea id={id + "-comment"} required maxLength={2000} rows={2} value={comment}
        disabled={busy} onChange={event => setComment(event.target.value)}
        className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm" />
      <button disabled={busy || status === currentStatus || !comment.trim()}
        className="rounded-lg bg-gray-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50">
        {busy ? "Saving…" : "Save status"}
      </button>
    </form>
  );
}
