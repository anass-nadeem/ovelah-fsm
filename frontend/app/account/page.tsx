"use client";

import { useState } from "react";
import Link from "next/link";
import {useRouter} from "next/navigation";
import { clearToken } from "@/lib/auth";

export default function AccountPage() {
  const router = useRouter();
  const [mode,setMode] = useState("login");
  const [message,setMessage] = useState("");
  const [busy,setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true); setMessage("");
    try {
      const res = await fetch("/api/staff/auth/staff/"+mode,{
        method:"POST", headers:{"Content-Type":"application/json"},body:JSON.stringify(data)
      });
      if (!res.ok) {
        const error = await res.json().catch(() => ({}));
        throw new Error(typeof error.detail === "string" ? error.detail :
          res.status === 422 ? "Check the form entries." : "Could not complete the request. Please retry.");
      }
      if (mode === "login") { clearToken(); router.replace("/"); }
      else if (mode === "recover") { setMode("redeem"); setMessage("Check your verified email for the code."); }
      else { setMode("login"); setMessage("Password set. Sign in with your email."); }
    } catch (error) { setMessage(error instanceof Error ? error.message : "Request failed."); }
    finally { setBusy(false); }
  }
  const input = "block w-full rounded border px-3 py-2 mt-1";
  return <main className="mx-auto max-w-md p-4 sm:p-8">
    <h1 className="mb-5 text-2xl font-semibold">{mode === "login" ? "Staff sign in" : mode === "recover" ? "Request recovery code" : "Set your password"}</h1>
    <form onSubmit={submit} className="space-y-4" key={mode}>
      {mode !== "redeem" && <><label className="block">Company code<input className={input} name="company" defaultValue="IES" required /></label>
      <label className="block">Work email<input className={input} type="email" name="email" autoComplete="username" required /></label></>}
      {mode === "redeem" && <label className="block">Code from your email<input className={input} name="code" required autoComplete="one-time-code" /></label>}
      {mode !== "recover" && <label className="block">{mode === "redeem" ? "New password (15 characters minimum)" : "Password"}<input className={input} type="password" name="password" minLength={mode === "redeem" ? 15 : 1} maxLength={256} required autoComplete={mode === "redeem" ? "new-password" : "current-password"} /></label>}
      <button disabled={busy} className="rounded bg-gray-900 px-4 py-2 text-white">{mode === "login" ? "Sign in" : mode === "recover" ? "Send code" : "Save password"}</button>
    </form>
    {message && <p role="status" className="my-3">{message}</p>}
    <nav className="mt-5 flex flex-wrap gap-4 text-sm underline">
    {Object.entries({login:"Sign in",recover:"Forgot password",redeem:"Use invitation or recovery code"}).filter(([key])=>key!==mode).map(([key,label])=><button key={key} onClick={()=>{setMode(key);setMessage("");}}>{label}</button>)}
    <Link href="/login">Shared company login</Link></nav>
  </main>;
}
