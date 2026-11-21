import { documentMoney, type DocumentDisplay } from "@/lib/documentDisplay";

type Props = {
  total: number;
  options?: DocumentDisplay;
  fallback?: string;
};

export default function QuotationSummary({
  total,
  options = {},
  fallback = "Rs. ",
}: Props) {
  const tax = options.vat_registration_number ? "VAT" : "tax";
  const label = options.tax_mode === "exclusive" ? `Subtotal before ${tax}` : "Total amount";
  return (
    <div className="flex justify-end">
      <div className="w-full max-w-sm rounded-xl border border-gray-200 bg-gray-50 p-5">
        <div className="flex items-center justify-between">
          <span className="text-sm text-gray-500">
            {label}
          </span>

          <span className="text-2xl font-semibold text-gray-900">
            {documentMoney(total, options, fallback)}
          </span>
        </div>
      </div>
    </div>
  );
}
