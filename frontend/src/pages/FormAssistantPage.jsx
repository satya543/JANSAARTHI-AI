import { useState } from 'react';
import { FileSpreadsheet, Upload, CheckCircle2, AlertTriangle, Download, ShieldAlert } from 'lucide-react';
import toast from 'react-hot-toast';
import AppLayout from '../components/AppLayout';
import { formService } from '../services/domainServices';

export default function FormAssistantPage() {
  const [formName, setFormName] = useState('Post-Matric Scholarship Application Form');
  const [formText, setFormText] = useState('');
  const [file, setFile] = useState(null);
  const [draft, setDraft] = useState(null);
  const [editedValues, setEditedValues] = useState({});
  const [approved, setApproved] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleExtract = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append('form_name', formName);
      fd.append('form_text', formText || 'Applicant full_name, date_of_birth, annual_income, state, bank_account');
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

  const handleDownloadDraft = () => {
    if (!draft) return;
    const payload = {
      notice: 'JANSAARTHI-AI Draft Application Summary — Never auto-submitted. Review before official portal entry.',
      form_name: draft.form_name,
      user_approved: approved,
      fields: editedValues,
      source_mappings: draft.mapped_fields,
      missing_fields: draft.missing_fields,
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `jansaarthi-form-draft-${draft.id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <AppLayout>
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="rounded-3xl border border-[#173A32]/12 bg-white p-6 sm:p-8">
          <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-[0.16em] text-[#245B4A]">
            <FileSpreadsheet className="h-4 w-4" /> Intelligent Form-Filling Assistant
          </span>
          <h1 className="mt-1 font-display text-3xl text-[#173A32]">
            Map Verified Vault Documents to Government Forms
          </h1>
          <p className="mt-1 text-sm text-[#52605B]">
            Every extracted value retains its source document and page reference. Nothing is ever fabricated or auto-submitted.
          </p>
        </div>

        <form onSubmit={handleExtract} className="rounded-3xl border border-[#173A32]/12 bg-white p-6 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="form-name" className="block text-xs font-semibold text-[#173A32] mb-1">
                Government Form Title
              </label>
              <input
                id="form-name"
                type="text"
                value={formName}
                onChange={(e) => setFormName(e.target.value)}
                className="w-full rounded-xl border border-[#173A32]/20 bg-[#F7F5ED] px-3.5 py-2.5 text-sm"
              />
            </div>
            <div>
              <label htmlFor="form-file" className="block text-xs font-semibold text-[#173A32] mb-1">
                Upload Form PDF / Image (Optional)
              </label>
              <input
                id="form-file"
                type="file"
                accept=".pdf,.png,.jpg,.jpeg,.txt"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
                className="w-full rounded-xl border border-[#173A32]/20 bg-[#F7F5ED] px-3 py-2 text-xs"
              />
            </div>
          </div>

          <div>
            <label htmlFor="form-text" className="block text-xs font-semibold text-[#173A32] mb-1">
              Paste Form Text or Required Field Names (Optional)
            </label>
            <textarea
              id="form-text"
              rows={3}
              value={formText}
              onChange={(e) => setFormText(e.target.value)}
              placeholder="e.g., Applicant Full Name, Annual Family Income, State, Bank Account IFSC..."
              className="w-full rounded-xl border border-[#173A32]/20 bg-[#F7F5ED] p-3 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-full bg-[#173A32] px-6 py-2.5 text-sm font-semibold text-[#F7F5ED] hover:bg-[#245B4A]"
          >
            <Upload className="h-4 w-4" />
            {loading ? 'Analyzing Form & Vault…' : 'Identify Fields & Map from Vault'}
          </button>
        </form>

        {draft && (
          <div className="space-y-6 rounded-3xl border border-[#173A32]/12 bg-white p-6">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#173A32]/10 pb-4">
              <div>
                <h2 className="font-display text-2xl text-[#173A32]">{draft.form_name}</h2>
                <p className="text-xs text-[#52605B]">Review every mapped field carefully before approving.</p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleApproveAndSave}
                  className="inline-flex items-center gap-1.5 rounded-full bg-[#245B4A] px-4 py-2 text-xs font-semibold text-white"
                >
                  <CheckCircle2 className="h-4 w-4" />
                  {approved ? 'Approved' : 'Approve Mapped Draft'}
                </button>
                <button
                  type="button"
                  onClick={handleDownloadDraft}
                  className="inline-flex items-center gap-1.5 rounded-full border border-[#173A32]/25 px-4 py-2 text-xs font-semibold text-[#173A32]"
                >
                  <Download className="h-4 w-4" /> Download Draft
                </button>
              </div>
            </div>

            <div className="space-y-3">
              <h3 className="text-xs font-bold uppercase tracking-wider text-[#245B4A]">
                Mapped Fields (With Source Document Provenance)
              </h3>
              {(draft.mapped_fields || []).map((field) => (
                <div key={field.field_key} className="grid gap-3 sm:grid-cols-12 items-center rounded-2xl border border-[#DCE8D8] bg-[#F7F5ED] p-3.5">
                  <div className="sm:col-span-4">
                    <p className="text-sm font-semibold text-[#173A32]">{field.label}</p>
                    <p className="text-[11px] text-[#52605B]">
                      Source: {field.source_document_name || 'Document Vault'} (p. {field.page_number || 1}) •{' '}
                      {Math.round((field.confidence || 0.85) * 100)}% confidence
                    </p>
                  </div>
                  <div className="sm:col-span-5">
                    <input
                      type="text"
                      value={editedValues[field.field_key] ?? field.value ?? ''}
                      onChange={(e) => setEditedValues((prev) => ({ ...prev, [field.field_key]: e.target.value }))}
                      className="w-full rounded-xl border border-[#173A32]/20 bg-white px-3 py-1.5 text-sm"
                    />
                  </div>
                  <div className="sm:col-span-3 text-right">
                    <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-1 text-[11px] font-medium text-amber-900">
                      <ShieldAlert className="h-3 w-3" /> Manual Verify
                    </span>
                  </div>
                </div>
              ))}
            </div>

            {(draft.missing_fields || []).length > 0 && (
              <div className="space-y-2 rounded-2xl border border-amber-200 bg-amber-50 p-4">
                <h3 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-amber-900">
                  <AlertTriangle className="h-4 w-4" /> Missing Information (Enter Manually)
                </h3>
                <div className="grid gap-3 sm:grid-cols-2">
                  {draft.missing_fields.map((mf) => (
                    <div key={mf.field_key}>
                      <label className="block text-xs font-semibold text-amber-950 mb-1">{mf.label}</label>
                      <input
                        type="text"
                        value={editedValues[mf.field_key] || ''}
                        onChange={(e) => setEditedValues((prev) => ({ ...prev, [mf.field_key]: e.target.value }))}
                        placeholder={mf.reason}
                        className="w-full rounded-xl border border-amber-300 bg-white px-3 py-1.5 text-sm"
                      />
                    </div>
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
