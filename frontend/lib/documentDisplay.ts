export type DocumentDisplay = {
  currency?: string | null;
  locale?: string | null;
  date_format?: string | null;
  time_zone?: string | null;
  vat_registration_number?: string | null;
  tax_mode?: string | null;
  tax_label?: string | null;
  net_amount?: number | string | null;
  tax_amount?: number | string | null;
};

export function documentMoney(value: number | string, options: DocumentDisplay, fallback = "") {
  const code = options.currency ? options.currency + " " : fallback;
  return code + Number(value).toLocaleString(options.locale || "en-PK", {
    minimumFractionDigits: 2, maximumFractionDigits: 2,
  });
}

export function documentDate(value: string, options: DocumentDisplay) {
  const [year, month, day] = value.split("-");
  if (!day || options.date_format === "iso") return value;
  return options.date_format === "mdy" ? `${month}/${day}/${year}` : `${day}/${month}/${year}`;
}

export function companyToday(timeZone?: string | null, now = new Date()) {
  if (!timeZone) return now.toISOString().slice(0, 10);
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone, year: "numeric", month: "2-digit", day: "2-digit",
  }).formatToParts(now);
  const date = Object.fromEntries(parts.map(({type, value}) => [type, value]));
  return `${date.year}-${date.month}-${date.day}`;
}
