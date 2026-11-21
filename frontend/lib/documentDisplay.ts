export type DocumentDisplay = {
  currency?: string | null;
  locale?: string | null;
  date_format?: string | null;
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
