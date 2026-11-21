"use client";

import { API_URL } from "@/lib/api";

import { useEffect, useState } from "react";
import { useIdentity } from "@/lib/identity";

const API = `${API_URL}/settings`;
const control = "mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm";
const assets = [
  ["logo", "Company logo"],
  ["letterhead", "Letterhead"],
  ["stamp", "Company stamp"],
  ["signature", "Authorized signature"],
] as const;
const contactFields = [
  ["company_name", "Company name", 200],
  ["ntn_number", "Tax registration number", 50],
  ["address", "Address", 500],
  ["phone", "Phone", 100],
  ["email", "Email", 150],
] as const;
const documentFields = [
  ["primary_colour", "Primary colour (#RRGGBB)", 7, "#[0-9a-fA-F]{6}"],
  ["secondary_colour", "Secondary colour (#RRGGBB)", 7, "#[0-9a-fA-F]{6}"],
  ["signatory", "Authorized signatory", 150],
  ["currency", "Currency code", 3, "[A-Z]{3}"],
  ["time_zone", "Company time zone (e.g. Europe/London)", 80],
  ["vat_registration_number", "UK VAT registration number", 40],
  ["tax_label", "Tax label", 32],
  ["quote_prefix", "Quotation prefix", 16, "[A-Z0-9][A-Z0-9-]{0,15}"],
  ["invoice_prefix", "Invoice prefix", 16, "[A-Z0-9][A-Z0-9-]{0,15}"],
  ["quote_payment_terms", "Quotation payment terms", 300],
  ["invoice_payment_terms", "Invoice payment terms", 300],
  ["quote_validity", "Quotation validity", 100],
  ["job_completion", "Default job completion period", 200],
] as const;
type Settings = {
  [K in typeof contactFields[number][0]]: string | null;
} & { document_settings: Record<string, string> | null; brand_assets: string[] };

export default function SettingsPage() {
  const identity = useIdentity();
  const writable = identity?.permissions.includes("settings.write") ?? false;
  const [settings, setSettings] = useState<Settings | null>(null);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    fetch(API + "/", { signal: controller.signal })
      .then(async (response) => {
        if (!response.ok) throw new Error();
        setSettings(await response.json());
      })
      .catch(() => {
        if (!controller.signal.aborted) setMessage("Could not load company settings.");
      });
    return () => controller.abort();
  }, []);

  async function save(path: string, options: RequestInit, success: string) {
    setBusy(true);
    setMessage("");
    try {
      const response = await fetch(API + path, options);
      const data = await response.json().catch(() => null);
      if (!response.ok) {
        const error = data?.detail;
        throw new Error(typeof error === "string" ? error : "Check the settings and try again.");
      }
      setSettings(data);
      window.dispatchEvent(new Event("company-settings-saved"));
      setMessage(success);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not save settings.");
    } finally {
      setBusy(false);
    }
  }

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const value = (name: string) => String(data.get(name) ?? "").trim() || null;
    const documents = Object.fromEntries(documentFields.map(([name]) => [name, value(name)]));
    void save("/", {
      method: "PUT",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({
        ...Object.fromEntries(contactFields.map(([name]) => [name, value(name)])),
        document_settings: {...documents, tax_label: value("tax_label") ?? "Tax", tax_rate: value("tax_rate") ?? "0",
          tax_mode: value("tax_mode"), date_format: value("date_format"), locale: value("locale")},
      }),
    }, "Settings saved.");
  }

  if (!settings) return <main className="p-6" role="status">{message || "Loading settings…"}</main>;
  const options = settings.document_settings ?? {};

  return (
    <main className="mx-auto max-w-4xl space-y-6 p-4 sm:p-6 md:p-10">
      <h1 className="text-3xl font-semibold">Company settings</h1>
      <p className="text-sm text-gray-600">Document settings apply to new quotations. Invoices inherit the settings saved with their quotation.</p>
      <p role="status" aria-live="polite" className="min-h-5 text-sm">{message}</p>
      <form onSubmit={submit} className="space-y-6 rounded-xl border bg-white p-5">
        <fieldset disabled={!writable || busy} className="grid gap-4 md:grid-cols-2">
          <legend className="mb-4 font-semibold">Company details</legend>
          {contactFields.map(([name, label, max]) => (
            <label key={name} className="block text-sm">{label}
              <input className={control} name={name} maxLength={max} type={name === "email" ? "email" : "text"}
                required={name === "company_name"} defaultValue={settings[name] ?? ""} />
            </label>
          ))}
        </fieldset>
        <fieldset disabled={!writable || busy} className="grid gap-4 md:grid-cols-2">
          <legend className="mb-4 font-semibold">Document defaults</legend>
          {documentFields.map(([name, label, max, pattern]) => (
            <label key={name} className="block text-sm">{label}
              <input className={control} name={name} maxLength={max} pattern={pattern} defaultValue={options[name] ?? ""} />
            </label>
          ))}
          <label className="text-sm">Tax treatment
            <select className={control} name="tax_mode" defaultValue={options.tax_mode ?? "none"}>
              <option value="none">No tax</option><option value="exclusive">Add tax to line prices</option>
              <option value="inclusive">Line prices include tax</option>
            </select>
          </label>
          <label className="text-sm">Tax rate (%)
            <input className={control} type="number" name="tax_rate" min="0" max="100" step="0.001" defaultValue={options.tax_rate ?? "0"} />
          </label>
          <label className="text-sm">Document date format
            <select className={control} name="date_format" defaultValue={options.date_format ?? ""}>
              <option value="">Default (DD/MM/YYYY)</option><option value="dmy">DD/MM/YYYY</option>
              <option value="mdy">MM/DD/YYYY</option><option value="iso">YYYY-MM-DD</option>
            </select>
          </label>
          <label className="text-sm">Number formatting
            <select className={control} name="locale" defaultValue={options.locale ?? ""}>
              <option value="">Default</option><option value="en-PK">English (Pakistan)</option><option value="en-GB">English (UK)</option>
              <option value="en-US">English (US)</option><option value="de-DE">German</option><option value="fr-FR">French</option>
            </select>
          </label>
        </fieldset>
        {writable && <button disabled={busy} className="rounded-lg bg-gray-900 px-4 py-2 text-sm text-white disabled:opacity-50">Save settings</button>}
      </form>
      {writable && <section className="space-y-4 rounded-xl border bg-white p-5">
        <h2 className="font-semibold">Branding images</h2>
        <p className="text-sm text-gray-600">PNG or JPEG, up to 4 MiB. Removing an image applies to future documents.</p>
        {assets.map(([kind, label]) => (
          <div key={kind} className="flex flex-wrap items-end gap-3">
            <label className="flex-1 text-sm">{label}
              <input className="mt-1 block w-full" type="file" accept="image/png,image/jpeg" disabled={busy}
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) void save("/branding/" + kind, {method: "PUT", headers: {"Content-Type": file.type}, body: file}, label + " saved.");
                  event.target.value = "";
                }} />
            </label>
            {settings.brand_assets.includes(kind) &&
              <button type="button" disabled={busy} className="rounded border px-3 py-1.5 text-sm"
                onClick={() => void save("/branding/" + kind, {method: "DELETE"}, label + " removed.")}>Remove {label.toLowerCase()}</button>}
          </div>
        ))}
      </section>}
    </main>
  );
}
