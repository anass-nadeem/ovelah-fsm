"use client";
import {createContext, useContext} from "react";

export type Identity = {
  user_id: number | null; full_name: string | null; email: string | null;
  role: string; company_id: number; company_code: string; company_name: string; permissions: string[];
  brand_logo: boolean; primary_colour: string | null; secondary_colour: string | null; currency: string | null;
  time_zone?: string | null;
};
export const IdentityContext = createContext<Identity | null>(null);
export const useIdentity = () => useContext(IdentityContext);
export function canOpen(identity: Identity, path: string) {
  if (path === "/") return identity.role !== "technician";
  const [, first,, action] = path.split("/");
  const resource = first === "clients" ? "customers" : first;
  const write = path.endsWith("/new") || action === "edit";
  return identity.permissions.includes(resource + (write ? ".write" : ".read"));
}
