import {SqlBlock} from './SqlBlock';
import type {DatabaseAnswer} from '../api/types';

export function DatabaseResult({result}: {result: DatabaseAnswer}) {
  const {rows, columns, sql, truncated, answer, summarized_rows} = result;
  return <section className="min-w-0 rounded-xl border border-slate-200 p-4 text-sm">
    <h3 className="mb-2 font-semibold text-indigo-700">Ask Database</h3>
    <p className="whitespace-pre-wrap">{answer}</p>
    {truncated && <p className="mt-2 font-medium text-amber-800">Results truncated to 100 rows.</p>}
    {summarized_rows > 0 && summarized_rows < rows.length &&
      <p className="mt-2 text-slate-600">Summary uses the first {summarized_rows} rows.</p>}
    <details className="mt-3">
      <summary className="cursor-pointer font-medium">Executed SQL</summary>
      <div className="mt-2"><SqlBlock title="Executed SQL" sql={sql}/></div>
    </details>
    <details className="mt-3">
      <summary className="cursor-pointer font-medium">Results ({rows.length} rows)</summary>
      <div className="mt-2 max-h-80 overflow-auto">
        <table className="w-full text-left">
          <thead className="sticky top-0 bg-slate-100"><tr>
            {columns.map((col,i) => <th className="p-2" key={i}>{col}</th>)}
          </tr></thead>
          <tbody>{rows.map((row,i) => <tr className="border-b" key={i}>
            {row.map((v,j) => <td className="p-2" key={j}>{v ?? 'NULL'}</td>)}
          </tr>)}</tbody>
        </table>
      </div>
    </details>
  </section>;
}
