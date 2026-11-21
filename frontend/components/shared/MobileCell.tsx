import type { ComponentProps } from "react";

export default function MobileCell({
  label,
  children,
  ...props
}: ComponentProps<"td"> & { label: string }) {
  return (
    <td role="cell" {...props}>
      <span aria-hidden="true" className="mobile-cell-label">{label}</span>
      <div className="mobile-cell-value">{children}</div>
    </td>
  );
}
