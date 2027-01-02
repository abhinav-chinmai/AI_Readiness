import {SqlBlock} from '../components/SqlBlock';
import {DatabaseResult} from '../components/DatabaseResult';
import {useRef, useState} from 'react';
import {useQuery, useQueryClient} from '@tanstack/react-query';
import {useSearchParams} from 'react-router-dom';
import {askQuestion, demoMode, listChats, loadChat} from '../api/client';
import type {Conversation, RetrievalMode, SavedTurn} from '../api/types';
import {Panel,PageHeading} from '../components/Panel';

const labels = {rag: 'Documents (RAG)', sql: 'SQL preview', database: 'Ask Database'};
const recentKey = ['conversations'];

export function Chat() {
  const [params, setParams] = useSearchParams();
  const [draft] = useState(() => crypto.randomUUID());
  const id = params.get('chat') || draft;
  const recent = useQuery({
    queryKey: recentKey, queryFn: listChats, enabled: !demoMode,
    refetchOnWindowFocus: false,
  });

  return <>
    <PageHeading title="Chat" description="Ask about documents, preview SQL or query Vertex."/>
    <div className="grid items-start gap-5 lg:grid-cols-[13rem_minmax(0,1fr)]">
      <aside aria-label="Conversations" className="rounded-xl border bg-white p-3">
        <button className="primary w-full" onClick={() => setParams({chat: crypto.randomUUID()})}>New chat</button>
        <h2 className="mb-2 mt-5 px-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Recent conversations</h2>
        <nav className="max-h-44 space-y-1 overflow-y-auto lg:max-h-[60vh]">
          {recent.data?.map(chat => <button key={chat.id} title={chat.title}
            aria-current={id===chat.id ? 'page' : undefined}
            onClick={() => setParams({chat: chat.id})}
            className={'block w-full truncate rounded-lg px-2 py-2 text-left text-sm ' +
              (id === chat.id ? 'bg-indigo-50 font-medium text-indigo-800' : 'hover:bg-slate-100')}>
            {chat.title}
          </button>)}
        </nav>
        {recent.isError && <p role="alert" className="text-sm text-red-700">History unavailable.</p>}
        <p className="mt-3 px-2 text-xs text-slate-500">{demoMode ? 'Demo session only' : 'Saved on this computer'}</p>
      </aside>
      <div className="min-w-0">
        <ConversationPane key={id} id={id} select={() => setParams({chat:id}, {replace:true})}/>
      </div>
    </div>
  </>;
}

function ConversationPane({id, select}: {id: string; select: () => void}) {
  const cache = useQueryClient();
  const key = ['conversation', id];
  const history = useQuery({
    queryKey: key, queryFn: () => loadChat(id), enabled: !demoMode,
    staleTime: Infinity,
    // A refresh can reconnect to a request still running on the server.
    refetchInterval: query => query.state.data?.some(t => t.id > 0 && !t.response && !t.error) ? 1500 : false,
  });
  const turns = history.data ?? [];
  const last = turns.at(-1);
  const [choice, setMode] = useState<RetrievalMode>();
  const mode = choice ?? last?.mode ?? 'rag';
  const [question,setQuestion] = useState('');
  const sending = useRef(false);
  const pending = turns.some(t => !t.response && !t.error);
  const blocked = pending || (!demoMode && (history.isLoading || history.isError));

  async function send(event: React.FormEvent) {
    event.preventDefault();
    const value = question.trim();
    if (!value || sending.current || blocked) return;
    sending.current = true;
    setQuestion('');
    select();
    const turn: SavedTurn = {id: -Date.now(), question:value, mode, response:null, error:null};
    const title = turns[0]?.question.slice(0,80) ?? value.slice(0,80);
    await cache.cancelQueries({queryKey: recentKey});
    cache.setQueryData<Conversation[]>(recentKey, (old = []) => [
      {id, title}, ...old.filter(chat => chat.id !== id),
    ]);
    cache.setQueryData(key, [...turns, turn]);
    // This closure keeps the originating chat key even after navigation.
    let completed: SavedTurn;
    try {
      const response = await askQuestion({question: value, mode, conversation_id:id});
      completed = {...turn, response};
    } catch (error) {
      completed = {...turn, error: error instanceof Error ? error.message : 'Reply unavailable.'};
    } finally {
      sending.current = false;
    }
    cache.setQueryData(key, [...turns, completed]);
  }

  function handleKey(event: React.KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key !== 'Enter' || event.shiftKey ||
        event.nativeEvent.isComposing || event.nativeEvent.keyCode === 229) return;
    event.preventDefault();
    if (!event.repeat) event.currentTarget.form?.requestSubmit();
  }

  if (!demoMode && history.isLoading) return <Panel>Opening conversation...</Panel>;
  if (history.isError && !history.data) return <Panel>
    <p role="alert">Unable to open this conversation.</p>
    <button className="secondary mt-3" onClick={() => history.refetch()}>Retry</button>
  </Panel>;
  return <><Panel className="mb-4"><label className="block text-sm font-medium mb-2" htmlFor="mode">Chat mode</label>
    <select id="mode" className="field max-w-sm" value={mode} disabled={blocked}
      onChange={event => setMode(event.target.value as RetrievalMode)}>
      <option value="rag">Documents (RAG)</option>
      <option value="sql">SQL preview</option>
      <option value="database">Ask Database</option>
    </select>
    {mode === 'database' && <p className="mt-2 text-sm text-slate-600">
      Runs a read-only Vertex query. Gemini receives the question, approved schema and up to 10 result rows.
    </p>}
    {mode === 'sql' && <p className="mt-2 text-sm text-slate-600">
      Gemini receives your question and the seven approved Vertex table schemas. No sample rows are sent. SQL is never run here.
    </p>}
    {demoMode&&<p className="mt-3 text-sm text-amber-700">Demo mode is active. Questions do not reach a model.</p>}</Panel><Panel className="min-h-[360px]"><div className="space-y-6" aria-live="polite">{turns.length===0&&!blocked&&<div className="my-12 text-center"><h2 className="font-semibold">What would you like to know?</h2><p className="text-sm mt-2 text-slate-500">{mode === 'database' ? 'Ask about Vertex clients, projects or employees.' : mode === 'sql' ? 'Describe the query you want to generate.' : 'Enter a question about your document collection.'}</p><button className="secondary mt-4" onClick={()=>setQuestion(mode !== 'rag' ? 'Which five clients have the largest total project budgets?' : 'What is the architecture of the AI Gateway?')}>Try an example</button></div>}{turns.map(turn=><article key={turn.id} className="space-y-3">
    <p className="text-right text-xs text-slate-500">{labels[turn.mode]}</p><div className="ml-auto max-w-[85%] rounded-xl bg-indigo-50 text-indigo-900 px-4 py-3 text-sm whitespace-pre-wrap">{turn.question}</div>{!turn.response && !turn.error ? null : turn.error?<p className="text-sm text-red-700" role="alert">{turn.error}</p>:
      turn.response && 'rows' in turn.response ? <DatabaseResult result={turn.response}/> :
      turn.response && 'sql' in turn.response ? (
        <SqlBlock title="SQL preview - not executed" sql={turn.response.sql}/>
      ) : <div className="rounded-xl border border-slate-200 p-4"><p className="text-sm leading-relaxed whitespace-pre-wrap">{turn.response?.answer}</p>{!!turn.response?.sources.length&&<div className="mt-4 border-t border-slate-100 pt-3"><h3 className="text-sm font-semibold mb-2">Retrieved sources</h3>{turn.response.sources.map((source,j)=><details className="rounded-lg bg-slate-50 p-3 mb-2 text-sm" key={source.id||j}><summary className="font-medium cursor-pointer">[Source {source.source_id}] {source.source_file}</summary><p className="mt-1 text-xs text-slate-500">{source.page_numbers?.length?'Pages '+source.page_numbers.join(', '):''} {source.slide_numbers?.length?'Slides '+source.slide_numbers.join(', '):''}</p>{source.excerpt&&<p className="mt-2 whitespace-pre-wrap">{source.excerpt}</p>}</details>)}</div>}</div>}</article>)}{blocked&&<p className="text-sm text-slate-500">{mode === 'database' ? 'Querying Vertex...' : mode === 'sql' ? 'Generating SQL...' : 'Retrieving evidence...'}</p>}</div><form onSubmit={send} className="mt-6 border-t border-slate-200 pt-4 flex gap-2 items-end"><label className="sr-only" htmlFor="question">Your question</label><textarea id="question" onKeyDown={handleKey} aria-describedby="chat-keys" className="field flex-1 resize-y min-h-[52px]" rows={2} placeholder="Ask a question…" value={question} onChange={e=>setQuestion(e.target.value)}/><button className="primary h-11" disabled={!question.trim()||blocked}>Send</button></form><p id="chat-keys" className="mt-2 text-xs text-slate-500">Enter to send  /  Shift+Enter for a new line</p></Panel></>;
}
