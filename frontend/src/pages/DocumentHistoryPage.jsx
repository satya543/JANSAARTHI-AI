import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileText, Trash2, Eye, Upload, History } from 'lucide-react';
import toast from 'react-hot-toast';
import AppLayout from '../components/AppLayout';
import PdfPreview from '../components/PdfPreview';
import { SkeletonList } from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import { documentService } from '../services/domainServices';

export default function DocumentHistoryPage() {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    documentService
      .getDocuments()
      .then((res) => {
        setDocuments(res.documents);
        if (res.documents.length) setSelectedDoc(res.documents[0]);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleDelete = async (id) => {
    await documentService.deleteDocument(id);
    const updated = documents.filter((d) => d.id !== id);
    setDocuments(updated);
    if (selectedDoc?.id === id) setSelectedDoc(updated[0] || null);
    toast.success('Document removed from vault');
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-navy-800">Document History</h1>
            <p className="text-sm text-slate-600">
              Review all uploaded certificates, OCR verification status, and extracted fields.
            </p>
          </div>
          <Link
            to="/documents/upload"
            className="inline-flex items-center gap-1.5 rounded-xl bg-navy-800 px-4 py-2 text-xs font-bold text-white hover:bg-navy-700"
          >
            <Upload className="h-4 w-4 text-teal-400" /> Upload New
          </Link>
        </div>

        {loading ? (
          <SkeletonList count={3} />
        ) : documents.length === 0 ? (
          <EmptyState
            icon={History}
            title="Your document vault is empty"
            description="Upload Aadhaar, Income, or Caste certificates to reuse them across schemes."
            action={
              <Link
                to="/documents/upload"
                className="rounded-xl bg-navy-800 px-4 py-2 text-xs font-bold text-white"
              >
                Upload First Document
              </Link>
            }
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-6 space-y-3">
              {documents.map((doc) => (
                <div
                  key={doc.id}
                  className={`flex items-center justify-between gap-3 rounded-2xl border p-4 transition-all ${
                    selectedDoc?.id === doc.id
                      ? 'border-teal-500 bg-teal-50/40'
                      : 'border-slate-200 bg-white'
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-navy-800/10 text-navy-800">
                      <FileText className="h-5 w-5" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-bold text-slate-900">{doc.fileName}</p>
                      <p className="text-xs text-slate-500">
                        {doc.documentType} • {new Date(doc.uploadedAt).toLocaleDateString('en-IN')}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      type="button"
                      onClick={() => setSelectedDoc(doc)}
                      className="rounded-lg p-2 text-slate-600 hover:bg-slate-100"
                      aria-label={`Preview ${doc.fileName}`}
                    >
                      <Eye className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(doc.id)}
                      className="rounded-lg p-2 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                      aria-label={`Delete ${doc.fileName}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <div className="lg:col-span-6">
              <PdfPreview document={selectedDoc} />
            </div>
          </div>
        )}
      </div>
    </AppLayout>
  );
}
