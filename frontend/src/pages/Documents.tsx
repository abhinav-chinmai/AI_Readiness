import {useQuery} from '@tanstack/react-query';
import {useState} from 'react';
import {getDocuments,demoMode} from '../api/client';
import {Panel,PageHeading} from '../components/Panel';
import {UploadDocument} from '../components/UploadDocument';

export function Documents() {
  return <>
    <PageHeading title="RAG Ingestion" description="Upload one document to extract its content."/>
    <UploadDocument/>
    <details className="mt-6">
      <summary className="cursor-pointer text-sm font-medium">Indexed documents</summary>
      <p className="my-3 text-sm text-slate-500">The inventory endpoint is pending. Uploads are not listed here yet.</p>
      <Inventory/>
    </details>
  </>;
}

function Inventory(){const [filter,setFilter]=useState('');const q=useQuery({queryKey:['documents'],queryFn:getDocuments,enabled:false,retry:false});const rows=(q.data??[]).filter(d=>d.source_file.toLowerCase().includes(filter.toLowerCase()));return <><Panel><div className="flex gap-3 items-center mb-5"><input className="field max-w-sm" aria-label="Filter documents" placeholder="Search by filename" value={filter} onChange={e=>setFilter(e.target.value)}/><button className="secondary" onClick={()=>q.refetch()} disabled={demoMode || q.isFetching}>Refresh</button></div>{demoMode?<p className="text-sm text-slate-500">Inventory is unavailable in demo mode.</p>:q.fetchStatus==="idle" && q.isPending ? null : q.isPending?<p>Loading documents…</p>:q.isError?<p className="text-sm text-red-700" role="alert">{q.error.message}</p>:rows.length===0?<p className="text-sm text-slate-500">No matching documents.</p>:<div className="overflow-x-auto"><table className="w-full text-sm text-left"><thead className="text-xs text-slate-500 bg-slate-50"><tr><th className="p-3">Filename</th><th className="p-3">Type</th><th className="p-3">Chunks</th></tr></thead><tbody>{rows.map(d=><tr key={d.id} className="border-b border-slate-100"><td className="p-3 font-medium">{d.source_file}</td><td className="p-3">{d.mime_type??'—'}</td><td className="p-3">{d.chunk_count??'—'}</td></tr>)}</tbody></table></div>}</Panel></>}
