"use client";
import Link from "next/link";
import { useRef, useEffect, useState } from "react";
import { useDataset } from "@/lib/data";

function Results({close}:{close:()=>void}){
 const [q,query]=useState("");
 const groups=useDataset("attack"),cves=useDataset("cves");
 const term=q.toLowerCase().trim();
 const results=[
 ...(groups.status==="ready"?groups.data.groups.filter(g=>[g.name,g.id,...g.aliases].join(" ").toLowerCase().includes(term)).slice(0,4).map(g=>({url:"/actors/view/?id="+encodeURIComponent(g.id),name:g.name,key:g.id})):[]),
 ...(cves.status==="ready"?cves.data.vulnerabilities.filter(v=>[v.cve,v.vendor,v.product,v.name].join(" ").toLowerCase().includes(term)).slice(0,6).map(v=>({url:"/vulnerabilities/?q="+encodeURIComponent(v.cve),name:v.vendor+" · "+v.product,key:v.cve})):[])
 ];
 return <>
 <div className="spread"><h2 id="finder-title">Search intelligence</h2><button className="btn btn-quiet" onClick={close}>Close</button></div>
 <input type="search" placeholder="CVE, product, vendor or group" aria-label="Search the dataset" value={q} onChange={e=>query(e.target.value)}/>
 <p className="small" role="status">{[groups.status,cves.status].includes("error")?"Some sources are unavailable.":[groups.status,cves.status].includes("loading")?"Loading…":!term?"Browse the snapshot":results.length?"Top matches":"No matches in this snapshot."}</p>
 {results.map(v=><Link key={v.key} onClick={close} href={v.url}><b>{v.name}</b><code>{v.key}</code></Link>)}
 </>
}
export function Finder(){
 const ref=useRef<HTMLDialogElement>(null);
 const [open,setOpen]=useState(false);
 function show(){setOpen(true);ref.current?.showModal()}
 useEffect(()=>{
  const listen=(e:KeyboardEvent)=>{if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();show()}};
  window.addEventListener("keydown",listen);return ()=>window.removeEventListener("keydown",listen)
 },[]);
 useEffect(()=>{if(open)ref.current?.querySelector("input")?.focus()},[open]);
 return <><button className="find" onClick={show} aria-label="Search intelligence" aria-keyshortcuts="Control+k Meta+k">
 <svg width="17" height="17" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="10" cy="10" r="7"/><path d="M15 15l7 7"/></svg>Search <kbd>Ctrl K</kbd></button>
 <dialog ref={ref} className="finder" aria-labelledby="finder-title" onClose={()=>setOpen(false)}>{open&&<Results close={()=>ref.current?.close()}/>}</dialog></>
}
