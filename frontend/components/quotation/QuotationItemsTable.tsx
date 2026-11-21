"use client";

import { API_URL } from "@/lib/api";

import MobileCell from "@/components/shared/MobileCell";

import { useEffect, useRef, useState } from "react";

export type QuotationRow = {
  id: string;
  item_id: number | null;
  description: string;
  qty: number;
  uom: string;
  unit_rate: number;
  vat_rate?: string;
};

type Item = {
  id: number;
  description: string;
  uom: string;
  default_rate: number | null;
  is_active: boolean;
};

type Props = {
  rows: QuotationRow[];
  onChange: (rows: QuotationRow[]) => void;
  title?: string;
  subtitle?: string;
  vat?: boolean;
};

export default function QuotationItemsTable({
  rows,
  onChange,
  title = "Quotation Items",
  subtitle = "Search an existing item or enter a manual item.",
  vat = false,
}: Props) {
  const [items, setItems] = useState<Item[]>([]);

  useEffect(() => {
    fetch(`${API_URL}/items/`)
      .then((response) => {
        if (!response.ok) {
          throw new Error(
            `Failed to load items: ${response.status}`
          );
        }

        return response.json();
      })
      .then((data) => {
        setItems(data);
      })
      .catch((error) => {
        console.error("Failed to load items:", error);
      });
  }, []);

  function addRow() {
    onChange([
      ...rows,
      {
        id: crypto.randomUUID(),
        item_id: null,
        description: "",
        qty: 1,
        uom: "",
        unit_rate: 0,
      },
    ]);
  }

  function removeRow(id: string) {
    onChange(
      rows.filter((row) => row.id !== id)
    );
  }

  function updateRow(
    id: string,
    field: keyof QuotationRow,
    value: string | number | null
  ) {
    onChange(
      rows.map((row) =>
        row.id === id
          ? {
              ...row,
              [field]: value,
            }
          : row
      )
    );
  }

  function selectItem(
    rowId: string,
    item: Item
  ) {
    onChange(
      rows.map((row) =>
        row.id === rowId
          ? {
              ...row,
              item_id: item.id,
              description: item.description,
              uom: item.uom,
              unit_rate: item.default_rate ?? 0,
            }
          : row
      )
    );
  }

  function clearSelectedItem(rowId: string) {
    onChange(
      rows.map((row) =>
        row.id === rowId
          ? {
              ...row,
              item_id: null,
            }
          : row
      )
    );
  }

  function amount(row: QuotationRow) {
    return row.qty * row.unit_rate;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-gray-900">
            {title}
          </h2>

          <p className="text-sm text-gray-500">
            {subtitle}
          </p>
        </div>

        <button
          type="button"
          onClick={addRow}
          className="rounded-lg bg-gray-900 px-4 py-2 text-sm font-medium text-white transition hover:bg-gray-800"
        >
          + Add Row
        </button>
      </div>

      <div className="overflow-x-auto rounded-xl border border-gray-200">
        <table role="table" aria-label="Editable line items" className="mobile-cards mobile-item-editor w-full min-w-[900px] border-collapse text-sm">
          <thead role="rowgroup">
            <tr role="row" className="border-b border-gray-200 bg-gray-50">
              <th role="columnheader" scope="col" className="w-14 px-3 py-3 text-left font-semibold text-gray-600">
                Sr.
              </th>

              <th role="columnheader" scope="col" className="min-w-[280px] px-3 py-3 text-left font-semibold text-gray-600">
                Description
              </th>

              <th role="columnheader" scope="col" className="w-24 px-3 py-3 text-left font-semibold text-gray-600">
                Qty
              </th>

              <th role="columnheader" scope="col" className="w-28 px-3 py-3 text-left font-semibold text-gray-600">
                UOM
              </th>

              <th role="columnheader" scope="col" className="w-36 px-3 py-3 text-left font-semibold text-gray-600">
                Unit Rate
              </th>

              <th role="columnheader" scope="col" className="w-36 px-3 py-3 text-right font-semibold text-gray-600">
                Amount
              </th>
              {vat && <th scope="col" className="px-3 py-3 text-left font-semibold text-gray-600">VAT rate</th>}

              <th role="columnheader" scope="col" aria-label="Actions" className="w-16 px-3 py-3"></th>
            </tr>
          </thead>

          <tbody role="rowgroup">
            {rows.map((row, index) => (
              <QuotationItemRow
                key={row.id}
                row={row}
                index={index}
                items={items}
                onSelectItem={selectItem}
                onClearItem={clearSelectedItem}
                onUpdate={updateRow}
                onRemove={removeRow}
                amount={amount}
                vat={vat}
              />
            ))}

            {rows.length === 0 && (
              <tr role="row">
                <td role="cell"
                  colSpan={vat ? 8 : 7}
                  className="px-6 py-12 text-center text-sm text-gray-500"
                >
                  No items added yet.
                  <br />
                  Click{" "}
                  <strong>+ Add Row</strong>{" "}
                  to begin.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <p className="hidden text-xs text-gray-400 xl:block">
        You can select and copy table rows normally using your
        mouse and keyboard.
      </p>
    </div>
  );
}


// ============================================================
// ITEM ROW
// ============================================================

type QuotationItemRowProps = {
  row: QuotationRow;
  index: number;
  items: Item[];
  onSelectItem: (
    rowId: string,
    item: Item
  ) => void;
  onClearItem: (rowId: string) => void;
  onUpdate: (
    id: string,
    field: keyof QuotationRow,
    value: string | number | null
  ) => void;
  onRemove: (id: string) => void;
  amount: (row: QuotationRow) => number;
  vat: boolean;
};

function QuotationItemRow({
  row,
  index,
  items,
  onSelectItem,
  onClearItem,
  onUpdate,
  onRemove,
  amount,
  vat,
}: QuotationItemRowProps) {
  const search = row.description;
  const [isOpen, setIsOpen] = useState(false);

  // Where the dropdown should sit on screen. Recalculated whenever
  // it opens, and kept in sync on scroll/resize while it's open.
  const [dropdownStyle, setDropdownStyle] = useState<{
    top?: number;
    bottom?: number;
    left: number;
    width: number;
    maxHeight: number;
  } | null>(null);

  const containerRef =
    useRef<HTMLDivElement>(null);

  function updateDropdownPosition() {
    const rect =
      containerRef.current?.getBoundingClientRect();

    if (!rect) return;
    const visual = window.visualViewport;
    const viewportTop = visual?.offsetTop ?? 0;
    const viewportBottom = viewportTop + (visual?.height ?? window.innerHeight);
    const below = viewportBottom - rect.bottom - 8;
    const above = rect.top - viewportTop - 8;
    const opensUp = below < 180 && above > below;

    setDropdownStyle({
      ...(opensUp ? { bottom: window.innerHeight - rect.top + 4 } : { top: rect.bottom + 4 }),
      left: rect.left,
      width: rect.width,
      maxHeight: Math.max(0, Math.min(288, opensUp ? above : below)),
    });
  }

  useEffect(() => {
    if (!isOpen) return;

    updateDropdownPosition();

    window.addEventListener(
      "scroll",
      updateDropdownPosition,
      true
    );

    window.addEventListener(
      "resize",
      updateDropdownPosition
    );
    const visual = window.visualViewport;
    visual?.addEventListener("resize", updateDropdownPosition);
    visual?.addEventListener("scroll", updateDropdownPosition);

    return () => {
      window.removeEventListener(
        "scroll",
        updateDropdownPosition,
        true
      );

      window.removeEventListener(
        "resize",
        updateDropdownPosition
      );
      visual?.removeEventListener("resize", updateDropdownPosition);
      visual?.removeEventListener("scroll", updateDropdownPosition);
    };
  }, [isOpen]);


  // Close dropdown when clicking outside. The dropdown below is
  // still a normal DOM child of this container (just visually
  // positioned with `fixed`), so this original check still works
  // unchanged.
  useEffect(() => {
    function handleClickOutside(
      event: PointerEvent
    ) {
      if (
        containerRef.current &&
        !containerRef.current.contains(
          event.target as Node
        )
      ) {
        setIsOpen(false);
      }
    }

    document.addEventListener(
      "pointerdown",
      handleClickOutside
    );

    return () => {
      document.removeEventListener(
        "pointerdown",
        handleClickOutside
      );
    };
  }, []);

  const searchTerm = search
    .trim()
    .toLowerCase();

  const filteredItems = items.filter(
    (item) => {
      if (!item.is_active) {
        return false;
      }

      if (!searchTerm) {
        return true;
      }

      return item.description
        .toLowerCase()
        .includes(searchTerm);
    }
  );

  function handleSearchChange(
    value: string
  ) {
    setIsOpen(true);

    // If the user starts manually editing the
    // description, it is no longer tied to the
    // selected master item.
    if (row.item_id !== null) {
      onClearItem(row.id);
    }

    onUpdate(
      row.id,
      "description",
      value
    );
  }

  function handleSelect(item: Item) {
    onSelectItem(row.id, item);
    setIsOpen(false);
  }

  return (
    <tr role="row" className="border-b border-gray-100 last:border-b-0">
      <MobileCell label="Sr." className="px-3 py-3 align-top text-gray-500">
        {index + 1}
      </MobileCell>

      <MobileCell label="Description" className="px-3 py-3">
        <div
          ref={containerRef}
          className="relative"
        >
          <input
            aria-label={`Description for line ${index + 1}`}
            value={search}
            onChange={(e) =>
              handleSearchChange(
                e.target.value
              )
            }
            onFocus={() => {
              setIsOpen(true);
            }}
            onKeyDown={(event) => {
              if (event.key === "Escape") setIsOpen(false);
            }}
            placeholder="Search item description..."
            className="w-full rounded-md border border-gray-200 px-3 py-2 outline-none focus:border-gray-900"
          />

          {isOpen && dropdownStyle && (
            <div
              style={dropdownStyle}
              className="fixed z-30 overflow-y-auto overscroll-contain rounded-lg border border-gray-200 bg-white shadow-lg"
            >
              {filteredItems.length > 0 ? (
                filteredItems.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleSelect(item)}
                    className="block w-full border-b border-gray-100 px-3 py-2 text-left transition last:border-b-0 hover:bg-gray-50"
                  >
                    <div className="text-sm font-medium text-gray-900">
                      {item.description}
                    </div>

                    <div className="mt-1 flex gap-4 text-xs text-gray-500">
                      <span>
                        UOM: {item.uom}
                      </span>

                      <span>
                        Rate:{" "}
                        {(
                          item.default_rate ??
                          0
                        ).toLocaleString(
                          "en-PK"
                        )}
                      </span>
                    </div>
                  </button>
                ))
              ) : (
                <div className="px-3 py-4 text-center text-sm text-gray-500">
                  No matching items found.
                </div>
              )}
            </div>
          )}
        </div>

        <div className="mt-2 text-xs text-gray-400">
          {row.item_id !== null
            ? "Master item selected"
            : "Manual item"}
        </div>
      </MobileCell>

      <MobileCell label="Qty" className="px-3 py-3 align-top">
        <input
          aria-label={`Quantity for line ${index + 1}`}
          inputMode="decimal"
          type="number"
          min="0"
          step="0.01"
          value={row.qty === 0 ? "" : String(row.qty)}
          onChange={(e) =>
            onUpdate(
              row.id,
              "qty",
              Number(e.target.value)
            )
          }
          className="w-full rounded-md border border-gray-200 px-2 py-2 outline-none focus:border-gray-900"
        />
      </MobileCell>

      <MobileCell label="UOM" className="px-3 py-3 align-top">
        <input
          aria-label={`Unit for line ${index + 1}`}
          value={row.uom}
          onChange={(e) =>
            onUpdate(
              row.id,
              "uom",
              e.target.value
            )
          }
          placeholder="Ea / Job"
          className="w-full rounded-md border border-gray-200 px-2 py-2 outline-none focus:border-gray-900"
        />
      </MobileCell>

      <MobileCell label="Unit Rate" className="px-3 py-3 align-top">
        <input
          aria-label={`Unit rate for line ${index + 1}`}
          inputMode="decimal"
          type="number"
          min="0"
          step="0.01"
          value={row.unit_rate}
          onChange={(e) =>
            onUpdate(
              row.id,
              "unit_rate",
              Number(e.target.value)
            )
          }
          className="w-full rounded-md border border-gray-200 px-2 py-2 text-right outline-none focus:border-gray-900"
        />
      </MobileCell>

      <MobileCell label="Amount" className="px-3 py-3 text-right align-top font-medium text-gray-900">
        {amount(row).toLocaleString("en-PK")}
      </MobileCell>
      {vat && (
        <MobileCell label="VAT rate (%)" className="px-3 py-3 align-top">
          <input aria-label={`VAT rate for line ${index + 1}`} type="number" inputMode="decimal"
            min="0" max="100" step="0.001" placeholder="Default" value={row.vat_rate ?? ""}
            onChange={event => onUpdate(row.id, "vat_rate", event.target.value)}
            className="w-full min-w-20 rounded-md border border-gray-200 px-2 py-2" />
        </MobileCell>
      )}

      <MobileCell label="Actions" className="px-3 py-3 align-top">
        <button
          type="button"
          onClick={() =>
            onRemove(row.id)
          }
          className="rounded-md px-2 py-1 text-gray-400 transition hover:bg-red-50 hover:text-red-600"
          title="Delete row"
          aria-label={`Remove line ${index + 1}`}
        >
          ×
        </button>
      </MobileCell>
    </tr>
  );
}
