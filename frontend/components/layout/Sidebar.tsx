"use client";

import { API_URL } from "@/lib/api";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";

import { clearToken } from "@/lib/auth";
import {canOpen, useIdentity} from "@/lib/identity";

type NavItem = {
  label: string;
  href: string;
  icon: (props: { className?: string }) => React.ReactElement;
};

function DashboardIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <rect x="2.5" y="2.5" width="6.5" height="6.5" rx="1.2" stroke="currentColor" strokeWidth="1.6" />
      <rect x="11" y="2.5" width="6.5" height="4" rx="1.2" stroke="currentColor" strokeWidth="1.6" />
      <rect x="11" y="8.5" width="6.5" height="9" rx="1.2" stroke="currentColor" strokeWidth="1.6" />
      <rect x="2.5" y="11" width="6.5" height="6.5" rx="1.2" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

function QuotationIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <path
        d="M5 2.5h7L17 6.5V17a0.5 0.5 0 0 1-0.5.5h-11A0.5 0.5 0 0 1 5 17V3a0.5 0.5 0 0 1 0-0.5Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <path d="M12 2.5V6.5H16" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M7.5 10.5H13.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M7.5 13.5H13.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function InvoiceIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <path
        d="M5 2.5h10a0.5 0.5 0 0 1 0.5 0.5v14l-2-1.3-2 1.3-2-1.3-2 1.3-2-1.3-2 1.3V3a0.5 0.5 0 0 1 0.5-0.5Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <path d="M7 7H13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M7 10H13" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function JobsIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <path
        d="M12.5 4.2a3.3 3.3 0 0 0-4.4 3.9L3 13.2v2.3h2.3l5.1-5.1a3.3 3.3 0 0 0 3.9-4.4l-2.1 2.1-1.7-.5-.5-1.7 2.1-2.1Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
    </svg>
  );
}

function BranchesIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <path
        d="M10 17.5S16 12.1 16 7.8a6 6 0 0 0-12 0C4 12.1 10 17.5 10 17.5Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
      <circle cx="10" cy="7.8" r="2.2" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

function ItemsIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <path d="M10 2.5 17 6.2V13.8L10 17.5 3 13.8V6.2L10 2.5Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M3 6.2 10 10 17 6.2" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M10 10V17.5" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

function SettingsIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <circle cx="10" cy="10" r="2.6" stroke="currentColor" strokeWidth="1.6" />
      <path
        d="M10 2.8v1.8M10 15.4v1.8M17.2 10h-1.8M4.6 10H2.8M15.1 4.9l-1.3 1.3M6.2 13.8l-1.3 1.3M15.1 15.1l-1.3-1.3M6.2 6.2 4.9 4.9"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
      />
    </svg>
  );
}

function ClientsIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <circle cx="7.5" cy="6.5" r="2.8" stroke="currentColor" strokeWidth="1.6" />
      <path d="M2.5 16.5c0-2.8 2.2-5 5-5s5 2.2 5 5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
      <circle cx="14" cy="6" r="2.1" stroke="currentColor" strokeWidth="1.5" />
      <path d="M12.8 11.7c2.4.2 4.2 2.2 4.2 4.8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function ExpensesIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <circle cx="10" cy="10" r="7.2" stroke="currentColor" strokeWidth="1.6" />
      <path d="M10 5.8v8.4M12.3 7.6c0-1-1-1.6-2.3-1.6-1.4 0-2.4.7-2.4 1.7 0 2.5 4.7 1.2 4.7 3.7 0 1-1 1.7-2.4 1.7-1.3 0-2.3-.6-2.3-1.6" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

function AssetsIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <path d="M3 6.5 10 3l7 3.5-7 3.5-7-3.5Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M3 6.5v7L10 17l7-3.5v-7" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <path d="M10 10v7" stroke="currentColor" strokeWidth="1.6" />
    </svg>
  );
}

function CreditsIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <rect x="2.5" y="5" width="15" height="10" rx="1.5" stroke="currentColor" strokeWidth="1.6" />
      <path d="M2.5 8.5h15" stroke="currentColor" strokeWidth="1.6" />
      <path d="M5 12h4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

function BalancesIcon({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 20 20" fill="none" className={className}>
      <path d="M4 4v12h12" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M7 13l3-3.5 2.5 2L16 7" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", href: "/", icon: DashboardIcon },
  { label: "Quotations", href: "/quotations", icon: QuotationIcon },
  { label: "Invoices", href: "/invoices", icon: InvoiceIcon },
  { label: "Jobs", href: "/jobs", icon: JobsIcon },
  { label: "Clients", href: "/clients", icon: ClientsIcon },
  { label: "Branches", href: "/branches", icon: BranchesIcon },
  { label: "Items", href: "/items", icon: ItemsIcon },
  { label: "Expenses", href: "/expenses", icon: ExpensesIcon },
  { label: "Assets", href: "/assets", icon: AssetsIcon },
  { label: "Credits", href: "/credits", icon: CreditsIcon },
  { label: "Balances", href: "/balances", icon: BalancesIcon },
  { label: "Settings", href: "/settings", icon: SettingsIcon },
];

function isActive(pathname: string, href: string) {
  if (href === "/") {
    return pathname === "/";
  }

  return pathname === href || pathname.startsWith(`${href}/`);
}

function CompanyMark({ logo, small = false }: { logo: string | null; small?: boolean }) {
  const identity = useIdentity();
  const isIES = identity?.company_code === "IES";
  const size = small ? 26 : 34;
  const defaultName = identity?.company_name === "Infinity Engineering Solutions" || identity?.company_name === "IES";
  const src = logo ?? (isIES ? "/ies-mark.png" : null);
  return (
    <div className="flex items-center gap-2.5">
      {src && <Image src={src} alt="" width={size} height={size} unoptimized className="shrink-0 rounded object-contain" />}
      <div className="leading-tight">
        <p className="font-[family-name:var(--font-display)] text-sm font-bold text-white">
          {isIES && defaultName ? "INFINITY" : identity?.company_name}
        </p>
        {isIES && defaultName && !small &&
          <p className="text-[10px] font-medium uppercase tracking-wider text-white/50">Engineering Solutions</p>}
      </div>
    </div>
  );
}

function SidebarContent({ logo, onNavigate }: { logo: string | null; onNavigate?: () => void }) {
  const router = useRouter();
  const identity = useIdentity();
  const pathname = usePathname();

  return (
    <div className="flex h-full flex-col bg-ies-navy-950">

      {/* Brand */}
      <div className="shrink-0 px-5 pt-6 pb-5">
        <CompanyMark logo={logo} />

        {/* Signature accent rule - echoes the blue/red divider on
            the real letterhead */}
        <div className="mt-5 h-[3px] w-full overflow-hidden rounded-full bg-white/10">
          <div className="h-full w-full bg-gradient-to-r from-ies-blue via-ies-blue to-ies-red"
            style={identity?.primary_colour || identity?.secondary_colour ? {
              background: `linear-gradient(90deg, ${identity.primary_colour ?? "#376aa8"}, ${identity.secondary_colour ?? "#c53e42"})`,
            } : undefined} />
        </div>
      </div>

      {/* Nav */}
      <nav aria-label="Main navigation" className="min-h-0 flex-1 space-y-0.5 overflow-y-auto overscroll-contain px-3">
        {identity?.permissions.includes("users.read") && <Link onClick={onNavigate} className="flex min-h-11 items-center px-3 py-2 text-white lg:min-h-0" href="/users">Staff accounts</Link>}
        {NAV_ITEMS.filter(item => identity && canOpen(identity,item.href)).map((item) => {
          const active = isActive(pathname, item.href);
          const Icon = item.icon;

          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={onNavigate}
              aria-current={active ? "page" : undefined}
              className={`group relative flex min-h-11 items-center gap-3 rounded-lg px-3 py-2.5 text-[13.5px] font-medium transition-colors lg:min-h-0 ${
                active
                  ? "bg-ies-navy-700 text-white"
                  : "text-white/60 hover:bg-ies-navy-800 hover:text-white/90"
              }`}
            >
              {active && (
                <span className="absolute left-0 top-1/2 h-5 w-[3px] -translate-y-1/2 rounded-r-full bg-ies-red"
                  style={{backgroundColor: identity?.secondary_colour ?? undefined}} />
              )}

              <Icon
                className={`h-[18px] w-[18px] shrink-0 ${
                  active ? "text-white" : "text-white/50 group-hover:text-white/80"
                }`}
              />

              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* Footer */}
      <div className="shrink-0 border-t border-white/10 px-5 py-3 lg:py-4">
        <p className="text-[11px] text-white/35">
          {identity?.full_name || "Company login"} · {identity?.company_code}
        </p>
        <p className="text-[11px] text-white/35">
          Internal ERP
        </p>

        <button
          type="button"
          onClick={async () => {
            if (identity?.user_id) {
              const response = await fetch("/api/staff/auth/staff/logout",{method:"POST"});
              if (!response.ok && response.status !== 401) { window.alert("Sign out failed. Please retry."); return; }
            }
            clearToken();
            onNavigate?.();
            router.replace("/login");
          }}
          className="mt-1 min-h-11 px-2 text-sm font-medium text-white/70 hover:text-white lg:mt-3 lg:min-h-0 lg:px-0 lg:text-[11px]"
        >
          Log Out
        </button>
      </div>

    </div>
  );
}

export default function Sidebar() {
  const pathname = usePathname();
  const identity = useIdentity();
  const menu = useRef<HTMLDialogElement>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [logo, setLogo] = useState<string | null>(null);
  useEffect(() => {
    if (!identity?.brand_logo) return;
    const controller = new AbortController();
    let objectUrl: string | undefined;
    fetch(`${API_URL}/branding/logo`, {signal: controller.signal})
      .then((response) => response.ok ? response.blob() : null)
      .then((image) => {
        if (image && !controller.signal.aborted) {
          objectUrl = URL.createObjectURL(image);
          setLogo(objectUrl);
        }
      }).catch(() => {});
    return () => {
      controller.abort();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [identity]);
  const visibleLogo = identity?.brand_logo ? logo : null;

  useEffect(() => {
    const desktop = window.matchMedia("(min-width: 64rem)");
    function closeAtDesktop() {
      if (desktop.matches && menu.current?.open) menu.current.close();
    }
    desktop.addEventListener("change", closeAtDesktop);
    return () => desktop.removeEventListener("change", closeAtDesktop);
  }, []);

  if (pathname === "/login" || pathname === "/account") {
    return null;
  }

  return (
    <>
      {/* Mobile top bar */}
      <div className="sticky top-0 z-20 flex items-center justify-between border-b border-gray-200 bg-ies-navy-950 px-4 py-2 lg:hidden">
        <CompanyMark logo={visibleLogo} small />

        <button
          type="button"
          onClick={() => {
            menu.current?.showModal();
            setMobileOpen(true);
          }}
          aria-label="Open navigation"
          aria-expanded={mobileOpen}
          aria-controls="mobile-navigation"
          className="grid size-11 shrink-0 place-items-center rounded-md text-white/80 hover:bg-white/10 hover:text-white"
        >
          <svg viewBox="0 0 20 20" fill="none" className="h-5 w-5">
            <path
              d="M3 5.5H17M3 10H17M3 14.5H17"
              stroke="currentColor"
              strokeWidth="1.6"
              strokeLinecap="round"
            />
          </svg>
        </button>
      </div>

      <dialog
        id="mobile-navigation"
        ref={menu}
        data-mobile-navigation
        aria-label="Navigation"
        onClose={() => setMobileOpen(false)}
        className="fixed inset-y-0 left-0 m-0 h-dvh max-h-none w-[min(21rem,calc(100vw-2.75rem))] max-w-none bg-ies-navy-950 text-white backdrop:bg-black/55 open:flex open:flex-col"
      >
        <div className="flex shrink-0 justify-end border-b border-white/10 p-1">
          <button type="button" aria-label="Close navigation" onClick={() => menu.current?.close()}
            className="grid size-11 place-items-center rounded-md text-xl hover:bg-white/10">×</button>
        </div>
        <div className="min-h-0 flex-1">
          <SidebarContent logo={visibleLogo} onNavigate={() => menu.current?.close()} />
        </div>
      </dialog>

      {/* Desktop sidebar */}
      <aside className="hidden w-60 shrink-0 lg:block">
        <div className="fixed h-screen w-60">
        <SidebarContent logo={visibleLogo} />
        </div>
      </aside>
    </>
  );
}
