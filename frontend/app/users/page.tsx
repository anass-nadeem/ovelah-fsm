"use client";
import {useEffect,useState} from "react";
import {useIdentity} from "@/lib/identity";

type User = {id:number; full_name:string; email:string; role:string; active:boolean};
type Event = {action:string; actor_id:number|null;target_id:number|null;occurred:number};
const roles = ["owner","office","technician"];
async function api(path:string,init?:RequestInit) {
  const response=await fetch("/api/staff/"+path,init);
  if (!response.ok) {
    const error=await response.json();
    throw new Error(typeof error.detail==="string"?error.detail:"Check the account details.");
  }
  return response.json();
}
export default function Staff() {
  const identity=useIdentity();
  const [users,setUsers]=useState<User[]>([]);
  const [events,setEvents]=useState<Event[]>([]);
  const [message,setMessage]=useState("");
  async function reload() {
    const [accounts, activity]=await Promise.all([api("users"),api("activity")]);
    setUsers(accounts);setEvents(activity);
  }
  useEffect(()=>{
    let active=true;
    Promise.all([api("users"),api("activity")]).then(([accounts,activity])=>{
      if (active) {setUsers(accounts);setEvents(activity);}
    }).catch(error=>{if(active)setMessage(error.message);});
    return ()=>{active=false;};
  },[]);
  async function change(path:string, method:string, body?:object) {
    try {
      await api(path,{method, headers:{"Content-Type":"application/json"},body:body?JSON.stringify(body):undefined});
      await reload();setMessage("Saved.");
    } catch(error) {setMessage(error instanceof Error?error.message:"Request failed.");}
  }
  return <main className="mx-auto max-w-4xl space-y-5 p-4 sm:p-6">
    <h1 className="text-2xl font-semibold">Staff accounts</h1>
    <form className="flex flex-wrap items-end gap-4" onSubmit={e=>{e.preventDefault();void change("users","POST",Object.fromEntries(new FormData(e.currentTarget)));}}>
      <label>Full name<input name="full_name" required className="block rounded border p-2"/></label>
      <label>Work email<input name="email" type="email" required className="block rounded border p-2"/></label>
      <label>Role<select name="role" defaultValue="office" className="block rounded border p-2">{roles.map(r=><option key={r}>{r}</option>)}</select></label>
      <button className="rounded bg-gray-900 p-2 text-white">Send invitation</button>
    </form>
    <p role="status">{message}</p>
    {users.map(user=><section key={user.id} className="flex flex-wrap items-center gap-4 border-t pt-3">
      <div><strong>{user.full_name}</strong><p>{user.email}</p></div>
      <label>Role <select disabled={user.id===identity?.user_id} value={user.role} onChange={e=>change("users/"+user.id,"PATCH",{role:e.target.value})}>{roles.map(r=><option key={r}>{r}</option>)}</select></label>
      <button disabled={user.id===identity?.user_id} onClick={()=>change("users/"+user.id,"PATCH",{active:!user.active})}>{user.active?"Deactivate":"Reactivate"}</button>
      <button disabled={!user.active} onClick={()=>change("users/"+user.id+"/recover","POST")}>Send recovery email</button>
    </section>)}
    <h2 className="pt-4 font-semibold">Recent account activity</h2>
    {events.map((event,i)=><p key={i}>{new Date(event.occurred*1000).toLocaleString()} · {event.action} · {users.find(u=>u.id===event.actor_id)?.full_name ?? "Company login or system"}</p>)}
  </main>;
}
