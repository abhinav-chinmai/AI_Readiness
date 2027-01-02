import {useEffect, useId, useRef, useState} from 'react';

export function SqlBlock({sql, title}: {sql: string; title: string}) {
  const id = useId();
  const code = useRef<HTMLElement>(null);
  const [state, setState] = useState<'idle' | 'copying' | 'copied' | 'manual'>('idle');

  useEffect(() => {
    if (state !== 'copied') return;
    const timer = window.setTimeout(() => setState('idle'), 2500);
    return () => window.clearTimeout(timer);
  }, [state]);

  async function copy() {
    setState('copying');
    try {
      await navigator.clipboard.writeText(sql);
      setState('copied');
    } catch {
      setState('manual');
      if (code.current) {
        code.current.focus();
        window.getSelection()?.selectAllChildren(code.current);
      }
    }
  }

  return <section aria-labelledby={id} className="rounded-xl bg-slate-900 p-4 text-slate-100">
    <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
      <h3 id={id} className="text-sm font-semibold text-indigo-200">{title}</h3>
      <button type="button" onClick={copy} disabled={state === 'copying'}
        aria-describedby={id}
        className="rounded-md border border-slate-500 px-3 py-1.5 text-sm font-medium hover:bg-slate-700 focus-visible:outline-white">
        {state === 'copied' ? 'Copied' : 'Copy SQL'}
      </button>
    </div>
    <div role="status" className="text-sm text-amber-200">
      {state === 'copied' && <span className="sr-only">SQL copied</span>}
      {state === 'manual' && <p className="mb-2">Automatic copy unavailable. Select the SQL below and press Ctrl+C or Cmd+C, or use Copy on your device.</p>}
    </div>
    <pre className="overflow-x-auto whitespace-pre-wrap break-words text-sm"><code ref={code} tabIndex={-1}>{sql}</code></pre>
  </section>;
}
