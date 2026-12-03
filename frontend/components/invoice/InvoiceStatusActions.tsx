"use client";

import { useState } from "react";
import StatusChangeForm from "@/components/shared/StatusChangeForm";
import RecordHistory from "@/components/shared/RecordHistory";

type Props = {
  invoiceId: number;
  currentStatus: string;
  onStatusChanged: (status: string) => void;
};

const API_URL = "http://127.0.0.1:8000";

export default function InvoiceStatusActions({
  invoiceId,
  currentStatus,
  onStatusChanged,
}: Props) {
  const [loading, setLoading] =
    useState(false);

  const [message, setMessage] =
    useState("");

  async function changeStatus(
    status: string, comment: string
  ) {
    if (status === currentStatus) {
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      const response = await fetch(
        `${API_URL}/invoices/${invoiceId}/status`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            status,
            comment,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail ||
            "Failed to update invoice status."
        );
      }

      onStatusChanged(data.status);

      setMessage(
        `Status changed to ${data.status}.`
      );
    } catch (error) {
      setMessage(
        error instanceof Error
          ? error.message
          : "Failed to update status."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-3">
      <StatusChangeForm key={currentStatus} currentStatus={currentStatus}
        statuses={["Draft", "Sent", "Paid"]} busy={loading} onChange={changeStatus} />
      <RecordHistory resource="invoices" id={invoiceId} version={currentStatus} />

      {message && (
        <p className="text-sm text-gray-500">
          {message}
        </p>
      )}
    </div>
  );
}
