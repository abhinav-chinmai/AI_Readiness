import {useRef, useState} from 'react';
import {useMutation} from '@tanstack/react-query';
import {askQuestion,demoMode} from '../api/client';
import type {ChatResponse} from '../api/types';
import {Panel,PageHeading} from '../components/Panel';
type Turn={question:string; response?:ChatResponse; error?:string};
export function Chat(){
  const [question,setQuestion]=useState('');
  const [turns,setTurns]=useState<Turn[]>([]);
  const sending = useRef(false);
  const mutation=useMutation({mutationFn:askQuestion, retry:false, onSettled:()=>{sending.current=false;},onSuccess:(response,input)=>setTurns(t=>[...t,{question:input.question,response}]),onError:(error,input)=>setTurns(t=>[...t,{question:input.question,error:error.message}])});
  function send(event: React.FormEvent) {
    event.preventDefault();
    const value = question.trim();
    if (!value || sending.current || mutation.isPending) return;
    sending.current = true;
    setQuestion('');
    mutation.mutate({question: value, mode: 'rag'});
  }

  function handleKey(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== 'Enter' || event.shiftKey ||
        event.nativeEvent.isComposing || event.nativeEvent.keyCode === 229) return;
    event.preventDefault();
    if (!event.repeat) event.currentTarget.form?.requestSubmit();
  }

  return <><PageHeading title="Chat" description="Ask a question and inspect the retrieved source references."/><Panel className="mb-4"><label className="block text-sm font-medium mb-2" htmlFor="mode">Retrieval mode</label><select id="mode" className="field max-w-sm" defaultValue="rag"><option value="rag">Documents (RAG)</option><option disabled value="mcp">Structured data (MCP) — planned</option><option disabled value="hybrid">Hybrid — planned</option></select>{demoMode&&<p className="mt-3 text-sm text-amber-700">Demo mode is active. Questions do not reach a model.</p>}</Panel><Panel className="min-h-[360px]"><div className="space-y-6" aria-live="polite">{turns.length===0&&!mutation.isPending&&<div className="my-12 text-center"><h2 className="font-semibold">What would you like to know?</h2><p className="text-sm mt-2 text-slate-500">Enter a question about your document collection.</p><button className="secondary mt-4" onClick={()=>setQuestion('What is the architecture of the AI Gateway?')}>Try an example</button></div>}{turns.map((turn,i)=><article key={i} className="space-y-3"><div className="ml-auto max-w-[85%] rounded-xl bg-indigo-50 text-indigo-900 px-4 py-3 text-sm whitespace-pre-wrap">{turn.question}</div>{turn.error?<p className="text-sm text-red-700" role="alert">{turn.error}</p>:<div className="rounded-xl border border-slate-200 p-4"><p className="text-sm leading-relaxed whitespace-pre-wrap">{turn.response?.answer}</p>{!!turn.response?.sources.length&&<div className="mt-4 border-t border-slate-100 pt-3"><h3 className="text-sm font-semibold mb-2">Retrieved sources</h3>{turn.response.sources.map((source,j)=><details className="rounded-lg bg-slate-50 p-3 mb-2 text-sm" key={source.id||j}><summary className="font-medium cursor-pointer">[Source {source.source_id}] {source.source_file}</summary><p className="mt-1 text-xs text-slate-500">{source.page_numbers?.length?'Pages '+source.page_numbers.join(', '):''} {source.slide_numbers?.length?'Slides '+source.slide_numbers.join(', '):''}</p>{source.excerpt&&<p className="mt-2 whitespace-pre-wrap">{source.excerpt}</p>}</details>)}</div>}</div>}</article>)}{mutation.isPending&&<p className="text-sm text-slate-500">Retrieving evidence…</p>}</div><form onSubmit={send} className="mt-6 border-t border-slate-200 pt-4 flex gap-2 items-end"><label className="sr-only" htmlFor="question">Your question</label><textarea id="question" onKeyDown={handleKey} aria-describedby="chat-keys" className="field flex-1 resize-y min-h-[52px]" rows={2} placeholder="Ask a question…" value={question} onChange={e=>setQuestion(e.target.value)}/><button className="primary h-11" disabled={!question.trim()||mutation.isPending}>Send</button></form><p id="chat-keys" className="mt-2 text-xs text-slate-500">Enter to send  /  Shift+Enter for a new line</p></Panel></>;
}
