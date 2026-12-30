import type {IndexingResult} from '../api/types';

export function IndexingStats({stats}: {stats: IndexingResult}) {
  const metrics = [
    ['Total chunks', stats.total_chunks],
    ['Vectors stored', stats.vectors_stored],
    ['Embedding dimensions', stats.embedding_dimension],
  ] as const;
  const groups = [
    ['Text', stats.text_chunks, 'bg-indigo-600'],
    ['Tables', stats.table_chunks, 'bg-teal-600'],
    ['Visual summaries', stats.visual_chunks, 'bg-amber-500'],
  ] as const;

  return <section className="mt-6" aria-labelledby="stats-title">
    <h2 id="stats-title" className="font-semibold">Indexing statistics</h2>
    <dl className="mt-3 grid gap-3 sm:grid-cols-3">
      {metrics.map(([label, value]) => <div key={label} className="rounded-lg bg-slate-50 p-4">
        <dt className="text-sm text-slate-600">{label}</dt>
        <dd className="mt-1 text-2xl font-semibold tabular-nums">{value.toLocaleString()}</dd>
      </div>)}
    </dl>
    <h3 className="mt-5 text-sm font-medium">Chunks by source</h3>
    <div aria-hidden="true" className="mt-2 flex h-2 overflow-hidden rounded-full bg-slate-100">
      {groups.map(([label, count, color]) =>
        <span key={label} className={color} style={{flexGrow: count}}/>)}
    </div>
    <ul className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-sm">
      {groups.map(([label, count, color]) => <li key={label} className="flex items-center gap-2">
        <span aria-hidden="true" className={'h-2 w-2 rounded-full ' + color}/>
        {label} <strong className="tabular-nums">{count.toLocaleString()}</strong>
      </li>)}
    </ul>
    <dl className="mt-5 grid gap-3 border-t pt-4 text-sm sm:grid-cols-2">
      <div><dt className="text-slate-500">Embedding model</dt>
        <dd className="break-all font-mono">{stats.embedding_model}</dd></div>
      <div><dt className="text-slate-500">Qdrant collection</dt>
        <dd className="break-all font-mono">{stats.collection_name}</dd></div>
    </dl>
    {stats.warnings.length > 0 && <div className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-950">
      <h3 className="font-semibold">Processing warnings</h3>
      <ul className="ml-4 list-disc break-words">
        {stats.warnings.map((warning, i) => <li key={i}>{warning}</li>)}
      </ul>
    </div>}
  </section>;
}
