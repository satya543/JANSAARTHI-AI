import { FileText, ShieldCheck, ExternalLink } from 'lucide-react';

export default function PdfPreview({ document }) {
  if (!document) {
    return (
      <div className="flex h-64 items-center justify-center rounded-2xl border border-slate-200 bg-slate-50 text-sm text-slate-500">
        Select or upload a document to preview extracted details.
      </div>
    );
  }

  const isImage = /\.(jpg|jpeg|png)$/i.test(document.fileName || '');

  return (
    <div className="rounded-2xl border border-slate-200 bg-white overflow-hidden shadow-2xs">
      <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-4 py-3">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="h-4 w-4 text-navy-800 shrink-0" />
          <span className="truncate text-sm font-semibold text-slate-800">
            {document.fileName}
          </span>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-semibold text-teal-700">
          <ShieldCheck className="h-3.5 w-3.5" />
          {document.status === 'verified' ? 'OCR Verified' : 'Needs Review'}
        </span>
      </div>

      <div className="p-4">
        {document.fileUrl && isImage ? (
          <img
            src={document.fileUrl}
            alt={document.fileName}
            className="max-h-64 w-full rounded-xl object-contain bg-slate-100"
          />
        ) : document.fileUrl ? (
          <iframe
            src={document.fileUrl}
            title={document.fileName}
            className="h-64 w-full rounded-xl border border-slate-200"
          />
        ) : (
          <div className="flex flex-col items-center justify-center rounded-xl bg-slate-50 py-10 text-center">
            <FileText className="h-10 w-10 text-navy-700/60" />
            <p className="mt-2 text-sm font-semibold text-slate-800">{document.documentType}</p>
            <p className="text-xs text-slate-500">Stored securely in Citizen Document Vault</p>
          </div>
        )}

        {document.extractedData && (
          <div className="mt-4">
            <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
              AI-Extracted Fields
            </h4>
            <dl className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {Object.entries(document.extractedData).map(([key, val]) => (
                <div key={key} className="rounded-lg bg-slate-50 px-3 py-2">
                  <dt className="text-[11px] font-medium text-slate-500">{key}</dt>
                  <dd className="text-xs font-semibold text-slate-900">{val}</dd>
                </div>
              ))}
            </dl>
          </div>
        )}

        {document.fileUrl && (
          <a
            href={document.fileUrl}
            target="_blank"
            rel="noreferrer"
            className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-teal-700 hover:underline"
          >
            Open Full Preview <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>
    </div>
  );
}
