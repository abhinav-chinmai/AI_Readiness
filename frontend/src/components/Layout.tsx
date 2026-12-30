import { NavLink, Outlet } from 'react-router-dom';
import { demoMode } from '../api/client';
const links=[['/','Overview'],['/chat','Chat'],['/documents','RAG Ingestion'],['/sources','Data sources']];
export function Layout() {
  return <div className="min-h-screen bg-slate-50 text-slate-900 md:flex">
    <aside className="border-b md:border-b-0 md:border-r border-slate-200 bg-white md:w-60 shrink-0 px-5 py-6">
      <div className="flex items-center gap-3 mb-7"><div className="grid place-items-center rounded-lg w-10 h-10 bg-indigo-600 text-white font-bold">AI</div><div className="font-semibold leading-tight">AI Readiness<span className="block text-xs font-normal text-slate-500 mt-1">Workspace</span></div></div>
      <nav aria-label="Main navigation" className="flex flex-wrap md:flex-col gap-1">{links.map(([path,label])=><NavLink key={path} to={path} end={path==='/'} className={({isActive})=>'rounded-lg px-3 py-2.5 text-sm font-medium transition '+(isActive?'bg-indigo-50 text-indigo-700':'text-slate-600 hover:bg-slate-100')}>{label}</NavLink>)}</nav>
    </aside>
    <div className="min-w-0 flex-1"><header className="flex justify-between items-center px-6 md:px-10 py-4 bg-white border-b border-slate-200"><span className="text-sm font-medium text-slate-700">Enterprise knowledge & data</span><span className="rounded-full border border-slate-200 bg-slate-50 text-slate-600 text-xs px-3 py-1.5">{demoMode?'Demo mode':'API mode'}</span></header><main className="max-w-6xl mx-auto p-6 md:p-10"><Outlet/></main></div>
  </div>;
}
