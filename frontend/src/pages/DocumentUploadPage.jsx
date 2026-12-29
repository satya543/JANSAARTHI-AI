import { useState } from 'react';
import toast from 'react-hot-toast';
import { Sparkles, Upload, AlertCircle } from 'lucide-react';
import AppLayout from '../components/AppLayout';
import FileUploader from '../components/FileUploader';
import PdfPreview from '../components/PdfPreview';
import FormField from '../components/FormField';
import { OCRProcessingIndicator, InlineButtonLoading } from '../components/Skeleton';
import { aiService, documentService } from '../services/domainServices';

const DOC_TYPES = [
  { value: 'aadhaar', label: 'Aadhaar Card' },
  { value: 'pan', label: 'PAN Card' },
  { value: 'income_certificate', label: 'Income Certificate' },
  { value: 'caste_certificate', label: 'Caste Certificate' },
  { value: 'ration_card', label: 'Ration Card' },
  { value: 'land_record', label: 'Landholding Record' },
  { value: 'bank_passbook', label: 'Bank Passbook' },
  { value: 'marksheet', label: 'Education Marksheet' },
  { value: 'domicile', label: 'Domicile Certificate' },
  { value: 'disability_certificate', label: 'Disability Certificate' },
  { value: 'other', label: 'Other Official Document' },
];

export default function DocumentUploadPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [documentType, setDocumentType] = useState('aadhaar');
  const [notes, setNotes] = useState('');
  const [uploading, setUploading] = useState(false);
  const [stage, setStage] = useState('idle');
  const [uploadedDoc, setUploadedDoc] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      toast.error('Please select a document file first.');
      return;
    }
    setUploading(true);
    setErrorMsg('');
    setStage('uploading');
    let savedDoc = null;
    try {
      savedDoc = await documentService.uploadDocument({
        file: selectedFile,
        documentType,
        notes,
      });
      setStage('ocr');
      try {
        const processed = await aiService.analyzeDocument(savedDoc.id);
        const extracted =
          processed?.ai_metadata?.extracted_data ||
          processed?.extracted_data ||
          processed?.extractedData ||
          savedDoc.extractedData ||
          null;
        const merged = {
          ...savedDoc,
          ...(processed?.document || processed || {}),
          extractedData: extracted,
        };
        setUploadedDoc(merged);
        toast.success('Document secured in your private vault and analyzed.');
      } catch {
        setUploadedDoc({ ...savedDoc, status: 'failed' });
        toast.error('Document stored safely, but AI extraction failed. You can retry from Document History.');
      }
      setSelectedFile(null);
      setNotes('');
    } catch (err) {
      const msg = err?.message || 'Document upload failed. Please check file format and size (max 10 MB).';
      setErrorMsg(msg);
      toast.error(msg);
    } finally {
      setUploading(false);
      setStage('idle');
    }
  };

  return (
    <AppLayout>
      <div className="space-y-6">
        <div className="rounded-3xl border border-[#10243A]/12 bg-white p-6 sm:p-8">
          <p className="text-[11px] font-bold uppercase tracking-[0.16em] text-[#315995]">
            Private Citizen Vault
          </p>
          <h1 className="font-display mt-1 text-3xl text-[#10243A] sm:text-4xl">
            Government Document Upload
          </h1>
          <p className="text-sm text-[#607184]">
            Files are stored in your private Supabase vault. Gemini extracts document fields when configured; Tesseract remains available as a fallback.
          </p>
        </div>

        <div className="grid gap-6 lg:grid-cols-12">
          <form
            onSubmit={handleUpload}
            className="lg:col-span-6 space-y-5 rounded-3xl border border-[#10243A]/12 bg-white p-6"
          >
            <FormField label="Document Category" required>
              <select
                value={documentType}
                onChange={(e) => setDocumentType(e.target.value)}
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#10243A] focus:border-[#245B9B] focus:outline-none"
              >
                {DOC_TYPES.map((dt) => (
                  <option key={dt.value} value={dt.value}>
                    {dt.label}
                  </option>
                ))}
              </select>
            </FormField>

            <FileUploader selectedFile={selectedFile} onFileSelect={setSelectedFile} />

            <FormField label="Notes (Optional)" hint="e.g. Issued by Mandal Tahsildar, 2026">
              <input
                type="text"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Any reference details..."
                className="w-full rounded-xl border border-[#10243A]/20 bg-[#F5F9FC] px-3.5 py-2.5 text-sm text-[#10243A] focus:border-[#245B9B] focus:outline-none"
              />
            </FormField>

            {errorMsg && (
              <div className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800" role="alert">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{errorMsg}</span>
              </div>
            )}

            {uploading && <OCRProcessingIndicator stage={stage} />}

            <button
              type="submit"
              disabled={uploading || !selectedFile}
              className="flex w-full items-center justify-center gap-2 rounded-full bg-[#10243A] py-3 text-sm font-semibold text-white hover:bg-[#1E3A5F] disabled:opacity-50 transition-colors"
            >
              {uploading ? (
              <InlineButtonLoading label={stage === 'ocr' ? 'Analyzing Document...' : 'Securing Document...'} />
              ) : (
                <>
                  <Upload className="h-4 w-4" /> Upload &amp; Extract Fields
                </>
              )}
            </button>
          </form>

          <div className="lg:col-span-6 space-y-3">
            <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-[0.14em] text-[#245B9B]">
              <Sparkles className="h-4 w-4" />
              <span>Document Preview &amp; Extracted Data</span>
            </div>
            <PdfPreview document={uploadedDoc} />
          </div>
        </div>
      </div>
    </AppLayout>
  );
}
