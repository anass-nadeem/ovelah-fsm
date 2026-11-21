"use client";
import {useEffect,useState} from "react";
import {useIdentity} from "@/lib/identity";

async function request(path:string, init?:RequestInit) {
  const response=await fetch("/api/staff/"+path,init);
  if (!response.ok) {
    if (response.status === 413) throw new Error("Photo exceeds 8 MiB.");
    const body=await response.json().catch(() => ({}));
    throw new Error(typeof body.detail==="string"?body.detail:"Check the submitted values.");
  }
  return response.json();
}
export default function JobWork({id,jobStatus,onProgress}:{
  id:number;
  jobStatus:string;
  onProgress:(status:string)=>void;
}) {
  const identity=useIdentity();
  const [staff,setStaff]=useState<{id:number;name:string}[]>([]);
  const [assigned,setAssigned]=useState("");
  const [notes,setNotes]=useState("");
  const [status,setStatus]=useState(jobStatus === "Completed" ? "Completed" : "In Progress");
  const [photos,setPhotos]=useState<{id:number;name:string}[]>([]);
  const [message,setMessage]=useState("");
  const isNamed=Boolean(identity?.user_id);
  useEffect(()=>{
    if (!isNamed) return;
    Promise.all([request("assignments/technicians"),request("assignments/"+id),request("attachments/"+id)])
      .then(([users,assignment,files])=>{setStaff(users);setAssigned(String(assignment.user_id??""));setNotes(assignment.completion_notes??"");setPhotos(files);})
      .catch(e=>setMessage(e.message));
  },[id,isNamed]);
  if (!isNamed) return null;
  async function save(path:string, body:object) {
    try {
      const saved = await request(path,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
      if (saved.user_id) setAssigned(String(saved.user_id));
      if (saved.status) onProgress(saved.status);
      setMessage("Saved.");
    } catch(e) {setMessage(e instanceof Error?e.message:"Save failed.");}
  }
  return <section className="my-4 space-y-3 rounded border bg-white p-4">
    <h2 className="font-semibold">Field work</h2>
    {identity?.permissions.includes("assignments.write") &&
      <label className="block">Assigned technician <select value={assigned} onChange={e=>void save("assignments/"+id,{user_id:Number(e.target.value)})}>
        <option value="" disabled>Choose a technician</option>{staff.map(u=><option key={u.id} value={u.id}>{u.name}</option>)}</select></label>}
    {assigned && <form className="space-y-2" onSubmit={e=>{e.preventDefault();void save("jobs/"+id+"/progress",{status,completion_notes:notes});}}>
      <label className="block">Progress <select value={status} onChange={e=>setStatus(e.target.value)}><option>In Progress</option><option>Completed</option></select></label>
      <label className="block">Work notes<textarea required maxLength={4000} className="block w-full rounded border p-2" value={notes} onChange={e=>setNotes(e.target.value)}/></label>
      <button className="rounded bg-gray-900 px-3 py-2 text-white">Save progress</button>
    </form>}
    <label className="block">Add job photo (JPEG or PNG, up to 8 MiB)
      <input type="file" accept="image/jpeg,image/png" className="block" onChange={async e=>{
        const file=e.target.files?.[0];if(!file)return;
        try {
          await request("attachments/"+id,{method:"POST",headers:{"Content-Type":file.type},body:file});
          setPhotos(await request("attachments/"+id));setMessage("Photo uploaded.");
        } catch(error) {setMessage(error instanceof Error?error.message:"Upload failed.");}
      }}/>
    </label>
    {photos.map(p=><a key={p.id} className="block underline" href={"/api/staff/attachments/"+id+"/"+p.id}>Download photo {p.id}</a>)}
    <p role="status">{message}</p>
  </section>;
}
