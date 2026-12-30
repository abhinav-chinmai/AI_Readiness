import {useState} from 'react';
import {useMutation} from '@tanstack/react-query';
import {demoMode, uploadDocument, uploadExtensions} from '../api/client';
import {Panel} from './Panel';
import {IndexingStats} from './IndexingStats';

export function UploadDocument() {
  const [file, setFile] = useState<File | null>(null);
  const upload = useMutation({mutationFn: uploadDocument, retry: false});
  const result = upload.data;

  return <Panel>
    <form aria-busy={upload.isPending} onSubmit={event => {
      event.preventDefault();
      if (!file || demoMode || upload.isPending || upload.isSuccess) return;
      upload.mutate({bytes: file, filename: file.name});
    }}>
      <label htmlFor="document" className="block font-semibold">Select a document</label>
      <p id="formats" className="mt-1 text-sm text-slate-500">
        {uploadExtensions.map(ext => ext.slice(1).toUpperCase()).join(', ')}
      </p>
      <div className="my-5 rounded-xl border border-dashed border-indigo-200 bg-indigo-50/50 p-5">
        <input id="document" type="file" aria-describedby="formats"
          className="block w-full text-sm file:mr-4 file:rounded-lg file:border-0 file:bg-white file:px-4 file:py-2 file:font-medium file:text-indigo-700 file:shadow-sm"
          accept={uploadExtensions.join(',')} disabled={upload.isPending}
          onChange={event => {
            upload.reset();
            setFile(event.target.files?.[0] ?? null);
          }}/>
        {file && <p className="mt-3 text-xs text-slate-600">{file.size.toLocaleString()} bytes</p>}
      </div>
      {demoMode && <p className="mb-4 text-sm text-amber-800">
        Demo mode keeps files on this device. To upload, set VITE_DEMO_MODE=false and restart Vite.
      </p>}
      <div className="flex flex-wrap gap-3">
        <button className="primary" disabled={!file || demoMode || upload.isPending || upload.isSuccess}>
          {upload.isPending ? 'Processing document...' : 'Upload document'}
        </button>
        {file && <button type="reset" className="secondary" disabled={upload.isPending}
          onClick={() => {setFile(null); upload.reset();}}>
          {result ? 'Choose another document' : 'Clear'}
        </button>}
      </div>
    </form>
    {upload.isError && <p role="alert" className="mt-4 text-sm text-red-700">{upload.error.message}</p>}
    <div role="status">
      {upload.isPending && <p className="mt-4 text-sm">Waiting for extraction and indexing to finish...</p>}
      {result && <div className="mt-5 rounded-lg bg-emerald-50 p-4 text-sm text-emerald-950">
        <h2 className="font-semibold">{result.message}</h2>
        <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 break-all">
          <dt>Filename</dt><dd>{result.filename}</dd>
          <dt>Document ID</dt><dd>{result.document_id}</dd>
          <dt>File ID</dt><dd>{result.file_id}</dd>
        </dl>
      </div>}
    </div>
    {result && <IndexingStats stats={result.indexing}/>}
  </Panel>;
}
