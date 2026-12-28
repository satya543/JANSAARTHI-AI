import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileText,
  Trash2,
  Eye,
  Upload,
  History,
  Download,
  RefreshCw,
  Search,
  AlertCircle,
} from 'lucide-react';
import toast from 'react-hot-toast';
import AppLayout from '../components/AppLayout';
import PdfPreview from '../components/PdfPreview';
import { DocumentCardSkeleton } from '../components/Skeleton';
import EmptyState from '../components/EmptyState';
import { aiService, documentService } from '../services/domainServices';

export default function DocumentHistoryPage() {
  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState('');
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [retryingId, setRetryingId] = useState(null);

  const loadDocuments = useCallback(() => {
    setLoading(true);
    setErrorMsg('');
    documentService
      .getDocuments()
      .then((res) => {
        const list = Array.isArray(res?.items)
          ? res.items
          : Array.isArray(res?.documents)
            ? res.documents
            : [];
        setDocuments(list);
        setSelectedDoc((prev) => (prev ? list.find((d) => d.id === prev.id) || list[0] || null : list[0] || null));
      })
      .catch((err) => {
        setDocuments([]);
        setErrorMsg(err?.message || 'Unable to load your documents right now.');
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  useEffect(() => {
    if (!selectedDoc?.id || selectedDoc.fileUrl) return undefined;
    let active = true;
    documentService.getDownloadUrl(selectedDoc.id).then((res) => {
      if (active && (res?.fileUrl || res?.url)) {
        setSelectedDoc((current) => current?.id === selectedDoc.id
          ? { ...current, fileUrl: res.fileUrl || res.url }
          : current);
      }
    }).catch(() => {});
    return () => { active = false; };
  }, [selectedDoc?.id, selectedDoc?.fileUrl]);

  const handleDelete = async (id) => {
    try {
      await documentService.deleteDocument(id);
      const updated = documents.filter((d) => d.id !== id);
      setDocuments(updated);
      if (selectedDoc?.id === id) setSelectedDoc(updated[0] || null);
      toast.success('Document removed from vault');
    } catch (err) {
      toast.error(err?.message || 'Failed to delete document');
    }
  };

  const handleDownload = async (id) => {
    try {
      const res = await documentService.getDownloadUrl(id);
      const downloadUrl = res?.fileUrl || res?.url;
      if (downloadUrl && downloadUrl !== '#') {
        const link = document.createElement('a');
        link.href = downloadUrl;
        link.download = res?.fileName || documents.find((doc) => doc.id === id)?.fileName || 'jansaarthi-document';
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.click();
      } else {
        toast.error('Signed download link unavailable.');
      }
    } catch (err) {
      toast.error(err?.message || 'Unable to generate download link.');
    }
  };

  const handleRetryOcr = async (id) => {
    setRetryingId(id);
    try {
      await aiService.analyzeDocument(id);
      toast.success('OCR extraction completed!');
      loadDocuments();
    } catch (err) {
      toast.error(err?.message || 'OCR retry failed');
    } finally {
      setRetryingId(null);
    }
  };

  const filtered = documents.filter((doc) => {
    const matchesSearch =
      !search.trim() ||
      (doc.fileName || '').toLowerCase().includes(search.toLowerCase()) ||
      (doc.documentType || '').toLowerCase().includes(search.toLowerCase());
    const matchesStatus = statusFilter === 'all' || (doc.status || 'uploaded') === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-3xl border border-[#10243A]/12 bg-white p-6">
          <div>
            <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#176B52]">
              Private Citizen Vault
            </p>
            <h1 className="font-display mt-1 text-3xl text-[#10243A] sm:text-4xl">
              Document History
            </h1>
            <p className="text-sm text-[#607184]">
              Review uploaded certificates, OCR extraction status, and signed downloads.
            </p>
          </div>
          <Link
            to="/documents/upload"
            className="inline-flex items-center gap-1.5 rounded-full bg-[#10243A] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#1E3A5F]"
          >
            <Upload className="h-4 w-4" /> Upload New
          </Link>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="relative flex-1 min-w-[220px] max-w-md">
            <Search className="absolute left-3.5 top-2.5 h-4 w-4 text-[#245B9B]" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by filename or type..."
              className="w-full rounded-full border border-[#10243A]/20 bg-white pl-10 pr-4 py-2 text-sm text-[#10243A] focus:border-[#245B9B] focus:outline-none"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            aria-label="Filter by processing status"
            className="rounded-full border border-[#10243A]/20 bg-white px-4 py-2 text-xs font-semibold text-[#10243A]"
          >
            <option value="all">All Statuses</option>
            <option value="uploaded">Uploaded</option>
            <option value="processing">OCR Processing</option>
            <option value="processed">Extraction Complete</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        {errorMsg && (
          <div className="flex items-center justify-between gap-3 rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-800" role="alert">
            <span className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" /> {errorMsg}
            </span>
            <button type="button" onClick={loadDocuments} className="font-bold underline">
              Retry
            </button>
          </div>
        )}

        {loading ? (
          <DocumentCardSkeleton count={3} />
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={History}
            title={documents.length === 0 ? 'Your document vault is empty' : 'No matching documents'}
            description={
              documents.length === 0
                ? 'Upload Aadhaar, Income, or Caste certificates to reuse them across schemes.'
                : 'Try clearing your search or status filter.'
            }
            action={
              <Link
                to="/documents/upload"
                className="rounded-full bg-[#10243A] px-5 py-2.5 text-xs font-semibold text-white"
              >
                Upload Document
              </Link>
            }
          />
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-6 space-y-3">
              {filtered.map((doc) => (
                <div
                  key={doc.id}
                  className={`flex items-center justify-between gap-3 rounded-2xl border p-4 transition-all ${
                    selectedDoc?.id === doc.id
                      ? 'border-[#245B9B] bg-[#E8F1FA]'
                      : 'border-[#10243A]/12 bg-white'
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-[#E6F4EF] text-[#176B52]">
                      <FileText className="h-4 w-4" />
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-sm font-bold text-[#10243A]">{doc.fileName}</p>
                      <p className="text-xs text-[#607184]">
                        {doc.documentType} • {doc.status || 'uploaded'} •{' '}
                        {doc.uploadedAt ? new Date(doc.uploadedAt).toLocaleDateString('en-IN') : 'Recent'}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    <button
                      type="button"
                      onClick={() => setSelectedDoc(doc)}
                      className="rounded-full p-2 text-[#245B9B] hover:bg-white"
                      aria-label={`Preview ${doc.fileName}`}
                    >
                      <Eye className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDownload(doc.id)}
                      className="rounded-full p-2 text-[#176B52] hover:bg-white"
                      aria-label={`Download original file ${doc.fileName}`}
                      title="Download original file"
                    >
                      <Download className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleRetryOcr(doc.id)}
                      disabled={retryingId === doc.id}
                      className="rounded-full p-2 text-[#10243A] hover:bg-white disabled:opacity-40"
                      aria-label={`Run OCR on ${doc.fileName}`}
                    >
                      <RefreshCw className={`h-4 w-4 ${retryingId === doc.id ? 'animate-spin' : ''}`} />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(doc.id)}
                      className="rounded-full p-2 text-[#B91C1C] hover:bg-red-50"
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
