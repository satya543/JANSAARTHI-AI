import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  CheckCircle2,
  AlertTriangle,
  ExternalLink,
  FileCheck2,
  FileSpreadsheet,
  HelpCircle,
  ShieldCheck,
  Upload,
} from 'lucide-react';
import AppLayout from '../components/AppLayout';
import { SectionLoading } from '../components/Skeleton';
import { documentService, schemeService } from '../services/domainServices';

function matchDocumentToVault(reqDoc, vaultDocs) {
  const reqName = (typeof reqDoc === 'string' ? reqDoc : reqDoc?.name || reqDoc?.code || '').toLowerCase();
  if (!reqName) {
    return { status: 'SOURCE_NOT_AVAILABLE', matchedDoc: null };
  }
  const hit = vaultDocs.find((d) => {
    const dt = (d.documentType || d.document_type || '').toLowerCase().replace(/_/g, ' ');
    const fn = (d.fileName || d.file_name || '').toLowerCase();
    return reqName.includes(dt) || dt.includes(reqName) || fn.includes(reqName.split(' ')[0]);
  });
  if (!hit) {
    return { status: 'MISSING', matchedDoc: null };
  }
  if (hit.status === 'processed' || hit.status === 'verified') {
    return { status: 'VERIFIED', matchedDoc: hit };
  }
  return { status: 'UPLOADED_NOT_VERIFIED', matchedDoc: hit };
}

function StatusBadge({ status }) {
  const styles = {
    VERIFIED: 'bg-[#E6F4EF] text-[#176B52]',
    UPLOADED_NOT_VERIFIED: 'bg-[#E8F1FA] text-[#245B9B]',
    MISSING: 'bg-amber-50 text-amber-800',
    NOT_REQUIRED: 'bg-slate-100 text-slate-600',
    SOURCE_NOT_AVAILABLE: 'bg-slate-100 text-slate-700',
    MANUAL_CONFIRMATION_REQUIRED: 'bg-[#E8F1FA] text-[#10243A]',
  };
  return (
    <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${styles[status] || styles.MANUAL_CONFIRMATION_REQUIRED}`}>
      {status.replace(/_/g, ' ')}
    </span>
  );
}

export default function ApplicationPrepWorkspacePage() {
  const { id } = useParams();
  const [scheme, setScheme] = useState(null);
  const [vaultDocs, setVaultDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    Promise.all([
      schemeService.getSchemeById(id),
      documentService.getDocuments().catch(() => ({ items: [] })),
    ])
      .then(([schemeRes, docsRes]) => {
        if (!active) return;
        setScheme(schemeRes?.scheme || schemeRes || null);
        setVaultDocs(docsRes?.items || docsRes?.documents || []);
      })
      .catch((err) => {
        if (active) setError(err?.message || 'Unable to load Application Preparation Workspace.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const officialUrl = scheme?.official_url || scheme?.application_url || scheme?.officialUrl || '';
  const docs = Array.isArray(scheme?.required_documents) ? scheme.required_documents : [];

  return (
    <AppLayout>
      <div className="mx-auto max-w-5xl space-y-6">
        <Link
          to={`/schemes/${id}`}
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#245B9B] hover:text-[#10243A]"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Scheme Details
        </Link>

        {loading ? (
          <SectionLoading rows={6} />
        ) : error || !scheme ? (
          <div className="rounded-2xl border border-red-200 bg-red-50 p-6 text-sm text-red-800">
            {error || 'Scheme not found.'}
          </div>
        ) : (
          <>
            <div className="rounded-3xl border border-[#10243A]/15 bg-gradient-to-r from-[#10243A] via-[#1B4268] to-[#176B52] p-6 sm:p-8 text-white shadow-md">
              <p className="font-mono text-[11px] uppercase tracking-[0.18em] text-[#A9DCC7]">
                Application Preparation Workspace
              </p>
              <h1 className="font-display mt-1 text-2xl sm:text-3xl text-white">{scheme.name}</h1>
              <p className="mt-1.5 text-xs text-[#D7E6F5]">
                {(scheme.level || 'Central').toUpperCase()} • {scheme.state || 'All India'}
                {scheme.ministry ? ` • ${scheme.ministry}` : ''}
              </p>
              <div className="mt-4 flex flex-wrap gap-2.5">
                {officialUrl ? (
                  <a
                    href={officialUrl}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex items-center gap-1.5 rounded-full bg-[#A9DCC7] px-4 py-2 text-xs font-bold text-[#10243A] hover:bg-white transition-colors"
                  >
                    Open Official Portal <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                ) : (
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-white/25 px-4 py-2 text-xs text-[#D7E6F5]">
                    Official portal URL not recorded in source
                  </span>
                )}
                <Link
                  to="/forms"
                  className="inline-flex items-center gap-1.5 rounded-full border border-white/25 bg-white/10 px-4 py-2 text-xs font-semibold text-white hover:bg-white/20"
                >
                  <FileSpreadsheet className="h-3.5 w-3.5 text-[#A9DCC7]" /> Open Form Assistant
                </Link>
              </div>
            </div>

            {/* Source-Backed Document Requirements */}
            <section className="rounded-3xl border border-[#10243A]/12 bg-white p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-display text-xl text-[#10243A]">Document Requirements &amp; Vault Match</h2>
                  <p className="text-xs text-[#607184]">
                    Strictly matched against source-documented requirements and your private Document Vault.
                  </p>
                </div>
                <Link
                  to="/documents/upload"
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#10243A] px-4 py-2 text-xs font-semibold text-white hover:bg-[#245B9B]"
                >
                  <Upload className="h-3.5 w-3.5" /> Upload to Vault
                </Link>
              </div>

              {docs.length === 0 ? (
                <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-900">
                  <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-amber-700" />
                  <div className="space-y-1">
                    <p className="font-bold">Source Document Requirements Not Specified</p>
                    <p>
                      The available source record does not specify the complete document requirements. Please verify with the official implementing authority.
                    </p>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  {docs.map((doc, idx) => {
                    const name = typeof doc === 'string' ? doc : doc.name || doc.code;
                    const required = typeof doc === 'object' ? doc.required !== false : true;
                    const match = matchDocumentToVault(doc, vaultDocs);
                    return (
                      <div
                        key={`${name}-${idx}`}
                        className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#10243A]/12 bg-[#F5F9FC] p-4"
                      >
                        <div className="space-y-0.5">
                          <p className="text-sm font-bold text-[#10243A]">
                            {name} {required ? <span className="text-[#B91C1C]">*</span> : <span className="text-xs font-normal text-[#607184]">(Optional)</span>}
                          </p>
                          <p className="text-xs text-[#607184]">
                            {doc.description || 'Listed in official scheme source record.'}
                            {match.matchedDoc ? ` • Matched file: ${match.matchedDoc.fileName}` : ''}
                          </p>
                        </div>
                        <StatusBadge status={match.status} />
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            {/* User's Current Private Vault Documents */}
            <section className="rounded-3xl border border-[#10243A]/12 bg-white p-6 space-y-3">
              <h2 className="font-display text-lg text-[#10243A] flex items-center gap-2">
                <FileCheck2 className="h-5 w-5 text-[#176B52]" /> Your Private Document Vault ({vaultDocs.length})
              </h2>
              {vaultDocs.length === 0 ? (
                <p className="text-xs text-[#607184]">
                  No documents uploaded yet. Upload your official certificates to reuse them across applications.
                </p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {vaultDocs.map((vd) => (
                    <div key={vd.id} className="rounded-2xl border border-[#10243A]/10 bg-[#F5F9FC] p-3.5 flex items-center justify-between">
                      <div>
                        <p className="text-xs font-bold text-[#10243A]">{vd.fileName}</p>
                        <p className="text-[11px] text-[#607184]">{vd.documentType} • {vd.status}</p>
                      </div>
                      {vd.status === 'processed' || vd.status === 'verified' ? (
                        <CheckCircle2 className="h-4 w-4 text-[#176B52]" />
                      ) : (
                        <HelpCircle className="h-4 w-4 text-[#245B9B]" />
                      )}
                    </div>
                  ))}
                </div>
              )}
              <p className="flex items-center gap-1.5 text-[11px] text-[#607184] pt-2 border-t border-[#10243A]/10">
                <ShieldCheck className="h-3.5 w-3.5 text-[#176B52]" />
                JANSAARTHI-AI never auto-submits government applications. Always review and submit on the official .gov.in portal.
              </p>
            </section>
          </>
        )}
      </div>
    </AppLayout>
  );
}
