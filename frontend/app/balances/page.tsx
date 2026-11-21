"use client";

import MobileCell from "@/components/shared/MobileCell";

import { useIdentity } from "@/lib/identity";

import { useEffect, useState } from "react";

type Balance = {
  name: string;
  unpaid_invoice_total: number | string;
  manual_receivable: number | string;
  manual_payable: number | string;
  net_balance: number | string;
};

const API_URL = "http://127.0.0.1:8000";

function money(value: number | string) {
  return Number(value || 0).toLocaleString("en-PK", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export default function BalancesPage() {
  const identity = useIdentity();
  const currency = identity?.currency ?? (identity?.company_code === "IES" ? "Rs." : "");
  const moneyPrefix = currency ? currency + " " : "";
  const [balances, setBalances] = useState<Balance[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    fetch(`${API_URL}/balances/customers`, {signal: controller.signal}).then(async (response) => {
      if (!response.ok) {
        throw new Error("Failed to load balances.");
      }

      setBalances(await response.json());
    }).catch((err) => {
      if (controller.signal.aborted) return;
      setError(
        err instanceof Error ? err.message : "Failed to load balances."
      );
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, []);

  const totalOwedToUs = balances.reduce(
    (sum, b) => sum + Math.max(0, Number(b.net_balance || 0)),
    0
  );

  const totalWeOwe = balances.reduce(
    (sum, b) => sum + Math.max(0, -Number(b.net_balance || 0)),
    0
  );

  return (
    <main className="min-h-screen bg-gray-50 p-4 sm:p-6 md:p-10">
      <div className="mx-auto max-w-5xl space-y-6">

        <div>
          <p className="text-sm font-medium text-gray-500">Balances</p>

          <h1 className="mt-1 text-3xl font-semibold tracking-tight text-gray-900">
            Customer Debt
          </h1>

          <p className="mt-2 text-sm text-gray-500">
            Automatically calculated from unpaid invoices, combined with
            any manual entries from the Credits page.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
            <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
              Owed To Us (Total)
            </p>
            <p className="mt-1 text-2xl font-semibold text-green-600">
              {moneyPrefix}{money(totalOwedToUs)}
            </p>
          </div>
          <div className="rounded-xl border border-gray-200 bg-white p-5 shadow-sm">
            <p className="text-xs font-medium uppercase tracking-wide text-gray-400">
              We Owe (Total)
            </p>
            <p className="mt-1 text-2xl font-semibold text-red-600">
              {moneyPrefix}{money(totalWeOwe)}
            </p>
          </div>
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="overflow-hidden rounded-xl border border-gray-200 bg-white shadow-sm">
          {loading ? (
            <div className="px-6 py-16 text-center text-sm text-gray-500">
              Loading balances...
            </div>
          ) : balances.length === 0 ? (
            <div className="px-6 py-16 text-center">
              <p className="text-sm font-medium text-gray-700">
                No outstanding balances.
              </p>
              <p className="mt-1 text-sm text-gray-500">
                Everything is settled - no unpaid invoices or open credit
                records right now.
              </p>
            </div>
          ) : (
            <table role="table" aria-label="Customer balances" className="mobile-cards w-full border-collapse text-sm">
              <thead role="rowgroup">
                <tr role="row" className="border-b border-gray-200 bg-gray-50">
                  <th role="columnheader" scope="col" className="px-4 py-3 text-left font-semibold text-gray-600">
                    Customer
                  </th>
                  <th role="columnheader" scope="col" className="px-4 py-3 text-right font-semibold text-gray-600">
                    Unpaid Invoices
                  </th>
                  <th role="columnheader" scope="col" className="px-4 py-3 text-right font-semibold text-gray-600">
                    Manual Adjustments
                  </th>
                  <th role="columnheader" scope="col" className="px-4 py-3 text-right font-semibold text-gray-600">
                    Net Balance
                  </th>
                </tr>
              </thead>
              <tbody role="rowgroup">
                {balances.map((b) => {
                  const net = Number(b.net_balance || 0);
                  const manualNet =
                    Number(b.manual_receivable || 0) -
                    Number(b.manual_payable || 0);

                  return (
                    <tr role="row"
                      key={b.name}
                      className="border-b border-gray-100 last:border-b-0 hover:bg-gray-50"
                    >
                      <MobileCell label="Customer" className="px-4 py-4 font-medium text-gray-900">
                        {b.name}
                      </MobileCell>
                      <MobileCell label="Unpaid Invoices" className="px-4 py-4 text-right text-gray-600">
                        {moneyPrefix}{money(b.unpaid_invoice_total)}
                      </MobileCell>
                      <MobileCell label="Manual Adjustments" className="px-4 py-4 text-right text-gray-600">
                        {manualNet === 0
                          ? "—"
                          : `${manualNet > 0 ? "+" : "-"}${moneyPrefix}${money(
                              Math.abs(manualNet)
                            )}`}
                      </MobileCell>
                      <MobileCell label="Net Balance"
                        className={`px-4 py-4 text-right font-semibold ${
                          net > 0
                            ? "text-green-600"
                            : net < 0
                            ? "text-red-600"
                            : "text-gray-500"
                        }`}
                      >
                        {net === 0
                          ? "Settled"
                          : net > 0
                          ? `Owes us ${moneyPrefix}${money(net)}`
                          : `We owe ${moneyPrefix}${money(Math.abs(net))}`}
                      </MobileCell>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>

      </div>
    </main>
  );
}
