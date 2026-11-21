export default function VatInvoiceFields({
  taxPoint, address, setTaxPoint, setAddress,
}: {
  taxPoint: string;
  address: string;
  setTaxPoint: (value: string) => void;
  setAddress: (value: string) => void;
}) {
  const control = "mt-1 w-full rounded-lg border border-gray-300 px-3 py-2 text-sm";
  return (
    <fieldset className="grid gap-3 sm:grid-cols-2">
      <label className="text-sm">
        VAT tax point
        <input className={control} type="date" required value={taxPoint}
          onChange={event => setTaxPoint(event.target.value)} />
      </label>
      <label className="text-sm">
        Customer billing address
        <textarea className={control} rows={2} maxLength={500} required value={address}
          onChange={event => setAddress(event.target.value)} />
      </label>
    </fieldset>
  );
}
