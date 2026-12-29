import { useState } from 'react';
import { FileSpreadsheet, Upload, CheckCircle2, AlertTriangle, Download, ShieldAlert, Info } from 'lucide-react';
import toast from 'react-hot-toast';
import AppLayout from '../components/AppLayout';
import { FormAssistantLoading } from '../components/Skeleton';
import { useLanguage } from '../context/LanguageContext';
import { formService } from '../services/domainServices';
import { buildFormDraftPdf } from '../utils/formDraftPdf';

const FIELD_GROUPS = [
  { title: 'Identity & family', keys: ['full_name', 'father_or_spouse_name', 'date_of_birth', 'gender', 'aadhaar_last4', 'pan_number'] },
  { title: 'Residence & category', keys: ['state', 'district', 'address', 'category', 'certificate_no'] },
  { title: 'Income & bank details', keys: ['annual_income', 'bank_account'] },
];

function groupFields(fields = []) {
  const remaining = new Map(fields.map((field) => [field.field_key, field]));
  const groups = FIELD_GROUPS.map(({ title, keys }) => ({
    title,
    fields: keys.map((key) => remaining.get(key)).filter(Boolean),
  })).filter((group) => group.fields.length > 0);
  if (remaining.size) groups.push({ title: 'Other details on this form', fields: [...remaining.values()] });
  return groups;
}

export default function FormAssistantPage() {
  const { language } = useLanguage();
  const [formName, setFormName] = useState('Post-Matric Scholarship Application Form');
  const [formText, setFormText] = useState('');
  const [file, setFile] = useState(null);
  const [draft, setDraft] = useState(null);
  const [editedValues, setEditedValues] = useState({});
  const [approved, setApproved] = useState(false);
  const [loading, setLoading] = useState(false);
  const missingGroups = groupFields(draft?.missing_fields || []);

  const handleExtract = async (e) => {
    e.preventDefault();
    if (!file && !formText.trim()) {
      toast.error('Upload a government form or paste its field labels first.');
      return;
    }
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('form_name', formName);
      fd.append('language', language || 'en');
      if (formText.trim()) {
        fd.append('form_text', formText.trim());
      }
      if (file) fd.append('file', file);
      const res = await formService.extractForm(fd);
      setDraft(res);
      setEditedValues(res.draft_payload || {});
      setApproved(Boolean(res.user_approved));
      toast.success('Form fields extracted and mapped from your Document Vault.');
    } catch (err) {
      toast.error(err?.message || 'Unable to extract form fields.');
    } finally {
      setLoading(false);
    }
  };

  const handleApproveAndSave = async () => {
    if (!draft) return;
    try {
      const res = await formService.updateForm(draft.id, {
        draft_payload: editedValues,
        user_approved: true,
        status: 'approved',
      });
      setDraft({ ...draft, ...res, user_approved: true });
      setApproved(true);
      toast.success('Draft approved. You can now download your structured summary.');
    } catch (err) {
      toast.error(err?.message || 'Failed to save draft.');
    }
  };

  const handleDownloadDraft = async () => {
    if (!draft) return;
    try {
      const blob = await buildFormDraftPdf(draft, editedValues, approved);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `jansaarthi-form-draft-${draft.id}.pdf`;
      a.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      toast.error(err?.message || 'Unable to create the PDF draft.');
    }
  };

  return (
    <AppLayout>
      <div className="form-assistant-page mx-auto max-w-5xl space-y-6">
        <div className="form-assistant-surface rounded-3xl border p-6 sm:p-8">
          <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.16em] text-[#245B9B]">
            <FileSpreadsheet className="h-4 w-4" /> Intelligent Form-Filling Assistant
          </span>
          <h1 className="mt-1 font-display text-3xl text-[#10243A]">
            Map Verified Vault Documents to Government Forms
          </h1>
          <p className="mt-1 text-sm text-[#607184]">
            Every extracted value retains its source document and page reference. Nothing is ever fabricated or auto-submitted.
          </p>
        </div>

        <form onSubmit={handleExtract} className="form-assistant-surface rounded-3xl border p-6 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="form-name" className="block text-xs font-semibold text-[#10243A] mb-1">
                Government Form Title
              </label>
              <input
                id="form-name"
                type="text"
                value={formName}
                onChange={(e) => setFormName(e.target.value)}
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="form-file" className="block text-xs font-semibold text-[#10243A] mb-1">
                Upload Form PDF / Image (Optional)
              </label>
              <input
                id="form-file"
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.docx,.txt"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3 py-2 text-xs"
              />
            </div>
          </div>

          <div>
            <label htmlFor="form-text" className="block text-xs font-semibold text-[#10243A] mb-1">
              Paste Form Text or Required Field Names (Optional)
            </label>
            <textarea
              id="form-text"
              rows={3}
              value={formText}
              onChange={(e) => setFormText(e.target.value)}
              placeholder="Paste the exact labels from the application form, one per line. For example: Applicant name, family income, district."
              className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] p-3 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-full bg-[#10243A] px-6 py-2.5 text-sm font-semibold text-[#F5F9FC] hover:bg-[#245B9B]"
          >
            <Upload className="h-4 w-4" />
            {loading ? 'Analyzing Form & Vault…' : 'Identify Fields & Map from Vault'}
          </button>
        </form>

        {loading && <FormAssistantLoading />}

        {!loading && draft && (
          <div className="form-assistant-surface space-y-6 rounded-3xl border p-6">
            {draft.form_structure && (
              <div className="form-assistant-subsection rounded-2xl border p-4 text-xs space-y-1">
                <p className="font-bold text-[#10243A]">
                  {draft.form_structure.form_title} • {draft.form_structure.issuing_authority}
                </p>
                <p className="text-[#4B5E73]">{draft.form_structure.submission_instructions}</p>
                {Array.isArray(draft.form_structure.required_attachments) && draft.form_structure.required_attachments.length > 0 && (
                  <p className="text-[#315995] font-semibold">
                    Detected Attachments: {draft.form_structure.required_attachments.join(', ')}
                  </p>
                )}
              </div>
            )}
            {draft.analysis_notice && (
              <div className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-sm text-amber-950" role="status">
                {draft.analysis_notice}
              </div>
            )}
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#10243A]/10 pb-4">
              <div>
                <h2 className="font-display text-2xl text-[#10243A]">{draft.form_name}</h2>
                <p className="text-xs text-[#607184]">Review every mapped field carefully before approving.</p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleApproveAndSave}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#245B9B] px-4 py-2 text-xs font-semibold text-white"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  {approved ? 'Approved' : 'Approve Mapped Draft'}
                </button>
                <button
                  type="button"
                  onClick={handleDownloadDraft}
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#10243A]/25 px-4 py-2 text-xs font-semibold text-[#10243A]"
                >
                  <Download className="h-4 w-4" /> Download Draft
                </button>
              </div>
            </div>

            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-[#245B9B]">
                  Details found in your documents
                </h3>
                <span className="text-xs text-[#607184]">{(draft.mapped_fields || []).length} mapped · {(draft.missing_fields || []).length} need your input</span>
              </div>
              {(draft.mapped_fields || []).length === 0 && (
                <p className="rounded-xl border border-[#DFE8F4] bg-[#EAF1FC] px-4 py-3 text-sm text-[#536177]">
                  No values were matched yet. Use the guided fields below to enter details from your original certificates or official records.
                </p>
              )}
              {(draft.mapped_fields || []).map((field) => (
                <div key={field.field_key} className="form-assistant-field-card rounded-2xl border p-4 space-y-2">
                  <div className="grid gap-3 sm:grid-cols-12 items-center">
                    <div className="sm:col-span-4">
                      <p className="text-sm font-semibold text-[#10243A]">{field.label}</p>
                      <p className="text-[11px] text-[#607184]">
                        Source: {field.source_document_name || 'Document Vault'} (p. {field.page_number || 1}) •{' '}
                        {Math.round((field.confidence ?? 0) * 100)}% field-name match
                      </p>
                    </div>
                    <div className="sm:col-span-5">
                      <input
                        type="text"
                        value={editedValues[field.field_key] ?? field.value ?? ''}
                        onChange={(e) => setEditedValues((prev) => ({ ...prev, [field.field_key]: e.target.value }))}
                        className="w-full rounded-xl border border-[#10243A]/20 bg-white px-3 py-1.5 text-sm"
                      />
                    </div>
                    <div className="sm:col-span-3 text-right">
                      <span className="inline-flex items-center gap-1 rounded-full bg-[#E8F1FC] px-2.5 py-1 text-[11px] font-semibold text-[#315995]">
                        <ShieldAlert className="h-3 w-3" /> {field.status === 'EXACT_FIELD_MATCH_FROM_DOCUMENT' ? 'Exact match · review value' : (field.status || 'Review suggested value')}
                      </span>
                    </div>
                  </div>
                  {field.explanation && (
                    <p className="flex items-start gap-1.5 text-[11px] text-[#4B5E73]">
                      <Info className="h-3.5 w-3.5 shrink-0 mt-0.5 text-[#245B9B]" />
                      <span><strong>What this means:</strong> {field.explanation} <strong className="ml-1">What to enter:</strong> {field.what_to_enter}</span>
                    </p>
                  )}
                </div>
              ))}
            </div>

            {(draft.missing_fields || []).length > 0 && (
              <div className="form-assistant-subsection space-y-4 rounded-2xl border p-4">
                <div>
                  <h3 className="flex items-center gap-1.5 text-sm font-bold text-[#17243A]">
                    <AlertTriangle className="h-4 w-4 text-[#C96F42]" /> Details to complete
                  </h3>
                  <p className="mt-1 text-xs text-[#607184]">These labels were not matched to a value in your vault. Check each note and enter only what the official form asks for.</p>
                </div>
                <div className="space-y-5">
                  {missingGroups.map((group) => (
                    <section key={group.title}>
                      <h4 className="mb-2 text-[11px] font-bold uppercase tracking-[.14em] text-[#536177]">{group.title}</h4>
                      <div className="grid gap-3 lg:grid-cols-2">
                      {group.fields.map((mf) => (
                    <div key={mf.field_key} className="form-assistant-field-card rounded-xl border p-4">
                      <div className="mb-2 flex items-center justify-between gap-2">
                        <label htmlFor={`missing-${mf.field_key}`} className="text-sm font-semibold text-[#17243A]">{mf.label}</label>
                        <span className={`rounded-full px-2 py-1 text-[10px] font-bold uppercase tracking-wide ${mf.required ? 'bg-[#F4DDD3] text-[#8B3F2C]' : 'bg-[#E7EAF0] text-[#5A6475]'}`}>
                          {mf.required ? 'Required' : 'If requested'}
                        </span>
                      </div>
                      <input
                        id={`missing-${mf.field_key}`}
                        type="text"
                        value={editedValues[mf.field_key] ?? ''}
                        onChange={(e) => setEditedValues((prev) => ({ ...prev, [mf.field_key]: e.target.value }))}
                        placeholder={`Enter ${mf.label.toLowerCase()}${mf.supporting_document ? ` from ${mf.supporting_document}` : ''}`}
                        className="w-full rounded-xl border border-[#D4E0F0] bg-white px-3 py-2.5 text-sm text-[#17243A] placeholder:text-[#8790A0]"
                      />
                      <p className="mt-2 text-xs leading-5 text-[#536177]"><strong>What to enter:</strong> {mf.what_to_enter || mf.explanation || 'Use the value requested by the official form.'}</p>
                      <p className="mt-1 text-[11px] text-[#7A6C5F]">Check against: {mf.supporting_document || 'the original official document'}</p>
                    </div>
                  ))}
                      </div>
                    </section>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}
