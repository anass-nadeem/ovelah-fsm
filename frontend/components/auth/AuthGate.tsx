"use client";

import {useEffect, useState} from "react";
import {usePathname, useRouter} from "next/navigation";
import {clearToken, getToken} from "@/lib/auth";
import {IdentityContext, canOpen, type Identity} from "@/lib/identity";

const API_URL = "http://127.0.0.1:8000";

export default function AuthGate({children}: {children: React.ReactNode}) {
  const path = usePathname();
  return path === "/login" || path === "/account" ? children : <PrivateGate>{children}</PrivateGate>;
}

function PrivateGate({children}: {children: React.ReactNode}) {
  const pathname = usePathname();
  const router = useRouter();
  const [identity,setIdentity] = useState<Identity | null>(null);
  const [failed,setFailed] = useState(false);
  useEffect(() => {
    let active = true;
    const original = window.fetch;
    const token = getToken();
    function expired() {
      clearToken();
      setIdentity(null);
      router.replace("/login");
    }
    window.fetch = async (input, init) => {
      const raw = input instanceof Request ? input.url : String(input);
      const url = new URL(raw, window.location.origin);
      let response: Response;
      if (url.origin !== API_URL) {
        response = await original(input, init);
      } else if (token) {
        const headers = new Headers(init?.headers);
        headers.set("Authorization", "Bearer " + token);
        response = await original(input, {...init,headers});
      } else {
        response = await original("/api/staff"+url.pathname+url.search,init);
      }
      if (active && response.status === 401 && (url.origin === API_URL ||
          (url.origin === window.location.origin && url.pathname.startsWith("/api/staff/")))) expired();
      return response;
    };
    function refreshIdentity() {
      window.fetch(API_URL+"/me", {cache:"no-store"}).then(async response=>{
        if (!active || response.status===401) return;
        if (!response.ok) throw new Error();
        const current: Identity = await response.json();
        if (active) {setIdentity(current);setFailed(false);}
      }).catch(()=>{if(active) setFailed(true);});
    }
    refreshIdentity();
    window.addEventListener("company-settings-saved", refreshIdentity);
    return ()=>{
      active=false;
      window.removeEventListener("company-settings-saved", refreshIdentity);
      window.fetch=original;
    };
  },[router]);

  const allowed = identity && canOpen(identity,pathname);
  useEffect(()=>{
    if (identity && !allowed) router.replace(identity.role==="technician" ? "/jobs" : "/");
  },[identity,allowed,router]);
  if (failed) return <p role="alert" className="p-6">Could not reach the ERP. Refresh to retry.</p>;
  if (!identity || !allowed) return null;
  return <IdentityContext.Provider key={identity.company_id + ":" + pathname} value={identity}>{children}</IdentityContext.Provider>;
}
