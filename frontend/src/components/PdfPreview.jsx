import { FileText, ShieldCheck, ExternalLink } from 'lucide-react';

export default function PdfPreview({ document }) {
  if (!document) {
    return (
      <div className="flex h-64 items-center justify-center rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] text-sm text-[#30352F]/70">
        Select or upload a document to preview extracted details.
      </div>
    );
  }

  const isImage = /\.(jpg|jpeg|png)$/i.test(document.fileName || '');

  return (
    <div className="rounded-2xl border border-[#B7C5A5] bg-[#F5F2E8] overflow-hidden">
      <div className="flex items-center justify-between border-b border-[#B7C5A5]/70 bg-[#E8EDDC] px-4 py-3">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="h-4 w-4 text-[#293F30] shrink-0" />
          <span className="truncate text-sm font-semibold text-[#293F30]">{document.fileName}</span>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-[#DCE3C8] px-3 py-0.5 text-[11px] font-semibold text-[#293F30]">
          <ShieldCheck className="h-3.5 w-3.5 text-[#405B43]" />
          {document.status === 'verified' ? 'OCR Verified' : 'Needs Review'}
        </span>
      </div>

      <div className="p-5">
        {document.fileUrl && isImage ? (
          <img
            src={document.fileUrl}
            alt={document.fileName}
            loading="lazy"
            className="max-h-64 w-full rounded-xl object-contain bg-[#E8EDDC]"
          />
        ) : document.fileUrl ? (
          <iframe
            src={document.fileUrl}
            title={document.fileName}
            className="h-64 w-full rounded-xl border border-[#B7C5A5]"
          />
        ) : (
          <div className="flex flex-col items-center justify-center rounded-xl bg-[#E8EDDC]/70 py-10 text-center">
            <FileText className="h-9 w-9 text-[#405B43]" />
            <p className="mt-2 text-sm font-semibold text-[#293F30]">{document.documentType}</p>
            <p className="text-xs text-[#30352F]/70">Stored securely in Citizen Document Vault</p>
          </div>
        )}

        {document.extractedData && (
          <div className="mt-4">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.14em] text-[#405B43]">
              AI-Extracted Fields
            </h4>
            <dl className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {Object.entries(document.extractedData).map(([key, val]) => (
                <div key={key} className="rounded-xl border border-[#D8D0BD] bg-white/70 px-3 py-2">
                  <dt className="text-[11px] font-medium text-[#30352F]/70">{key}</dt>
                  <dd className="text-xs font-semibold text-[#293F30]">{val}</dd>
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
            className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-[#405B43] hover:underline"
          >
            Open Full Preview <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>
    </div>
  );
}
