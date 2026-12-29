import { FileText, ShieldCheck, ExternalLink } from 'lucide-react';

export default function PdfPreview({ document }) {
  if (!document) {
    return (
      <div className="flex h-64 items-center justify-center rounded-2xl border border-[#10243A]/15 bg-white text-sm text-[#607184]">
        Select or upload a document to preview extracted details.
      </div>
    );
  }

  const isImage = /\.(jpg|jpeg|png)$/i.test(document.fileName || '');
  const isWord = /\.docx$/i.test(document.fileName || '');
  const extracted =
    document.extractedData || document.extracted_data || document.ai_metadata?.extracted_data || null;
  const hasExtracted = extracted && typeof extracted === 'object' && Object.keys(extracted).length > 0;
  const statusLabel =
    document.status === 'processed' || document.status === 'verified'
      ? 'AI Extracted'
      : document.status === 'processing'
        ? 'OCR Processing'
        : document.status === 'failed'
          ? 'OCR Failed'
          : 'Uploaded';

  return (
    <div className="rounded-2xl border border-[#10243A]/15 bg-white overflow-hidden shadow-sm">
      <div className="flex items-center justify-between border-b border-[#10243A]/10 bg-[#F5F9FC] px-4 py-3">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="h-4 w-4 text-[#245B9B] shrink-0" />
          <span className="truncate text-sm font-semibold text-[#10243A]">{document.fileName}</span>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-[#E8F1FC] px-3 py-0.5 text-[11px] font-semibold text-[#315995]">
          <ShieldCheck className="h-3.5 w-3.5 text-[#315995]" />
          {statusLabel}
        </span>
      </div>

      <div className="p-5">
        {document.fileUrl && isWord ? (
          <div className="rounded-xl border border-[#10243A]/10 bg-[#F5F9FC] p-5 text-center">
            <FileText className="mx-auto h-9 w-9 text-[#245B9B]" />
            <p className="mt-2 text-sm font-semibold text-[#10243A]">Word document</p>
            <p className="mt-1 text-xs text-[#607184]">The original file is available from your private vault.</p>
            <a href={document.fileUrl} download={document.fileName} className="mt-3 inline-flex rounded-full bg-[#245B9B] px-4 py-2 text-xs font-semibold text-white">
              Download Word file
            </a>
          </div>
        ) : document.fileUrl && isImage ? (
          <img
            src={document.fileUrl}
            alt={document.fileName}
            loading="lazy"
            className="max-h-64 w-full rounded-xl object-contain bg-[#F5F9FC]"
          />
        ) : document.fileUrl ? (
          <iframe
            src={document.fileUrl}
            title={document.fileName}
            className="h-64 w-full rounded-xl border border-[#10243A]/15"
          />
        ) : (
          <div className="flex flex-col items-center justify-center rounded-xl bg-[#F5F9FC] border border-[#10243A]/10 py-10 text-center">
            <FileText className="h-9 w-9 text-[#245B9B]" />
            <p className="mt-2 text-sm font-semibold text-[#10243A]">{document.documentType}</p>
            <p className="text-xs text-[#607184]">Stored securely in Citizen Document Vault</p>
          </div>
        )}

        {hasExtracted && (
          <div className="mt-4">
            <h4 className="text-[11px] font-bold uppercase tracking-[0.14em] text-[#315995]">
              AI-Extracted Fields
            </h4>
            <dl className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
              {Object.entries(extracted).map(([key, val]) => (
                <div key={key} className="rounded-xl border border-[#10243A]/12 bg-[#F5F9FC] px-3 py-2">
                  <dt className="text-[11px] font-medium text-[#607184]">{key}</dt>
                  <dd className="text-xs font-semibold text-[#10243A] break-words">
                    {val === null || val === undefined
                      ? '—'
                      : typeof val === 'object'
                        ? JSON.stringify(val)
                        : String(val)}
                  </dd>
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
            className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-[#245B9B] hover:underline"
          >
            Open Full Preview <ExternalLink className="h-3.5 w-3.5" />
          </a>
        )}
      </div>
    </div>
  );
}
